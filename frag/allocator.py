"""A caching allocator modelled on PyTorch's, and a fragmentation-aware OOM detector.

The real project instruments the PyTorch CUDA caching allocator; this reproduces its
behaviour in pure Python so the phenomenon can be studied without a GPU. The allocator
keeps a pool of freed blocks and reuses a block only if a free one is large enough; it
splits larger blocks and, like the real allocator, does not merge freed neighbours across
the segment boundaries it was carved into. That non-coalescing reuse is exactly what
produces fragmentation-driven out-of-memory: enough total memory is free, but no single
block is big enough for the next request. The detector distinguishes that from a genuine
capacity OOM and points at the allocations responsible.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Block:
    size: int
    free: bool = True
    tensor_id: int | None = None


class CachingAllocator:
    def __init__(self, pool_bytes: int, split_min: int = 1, exact_fit: bool = False):
        self.pool = pool_bytes
        self.reserved = 0            # bytes carved from the pool into blocks
        self.blocks: list[Block] = []
        self.split_min = split_min
        # exact_fit models segregated size-class reuse (the fix): a freed block is reused only
        # by a request of the same bucket size, so a small request never carves a large block.
        self.exact_fit = exact_fit
        self.events = []
        self.oom = None

    def _best_fit_free(self, size):
        best, best_i = None, -1
        for i, b in enumerate(self.blocks):
            if not b.free:
                continue
            if self.exact_fit:
                if b.size == size:
                    return i
                continue
            if b.size >= size and (best is None or b.size < best.size):
                best, best_i = b, i
        return best_i

    def malloc(self, size, tensor_id, t):
        idx = self._best_fit_free(size)
        if idx >= 0:
            b = self.blocks[idx]
            # Split if the leftover is worth keeping (as PyTorch does), else use whole block.
            if b.size - size >= self.split_min:
                leftover = Block(b.size - size, free=True)
                b.size = size
                self.blocks.insert(idx + 1, leftover)
            b.free = False
            b.tensor_id = tensor_id
            self.events.append((t, "reuse", size, tensor_id))
            return True
        # Need to carve a fresh block from the unreserved pool.
        if self.reserved + size <= self.pool:
            self.reserved += size
            self.blocks.append(Block(size, free=False, tensor_id=tensor_id))
            self.events.append((t, "reserve", size, tensor_id))
            return True
        # Cannot serve: is it a fragmentation OOM or a genuine one?
        free_total = sum(b.size for b in self.blocks if b.free) + (self.pool - self.reserved)
        largest_free = max([b.size for b in self.blocks if b.free] + [self.pool - self.reserved])
        self.oom = {
            "requested": size, "free_total": free_total, "largest_free_block": largest_free,
            "fragmentation": free_total >= size,  # enough total, no single block
            "reserved": self.reserved, "n_blocks": len(self.blocks),
            "free_blocks": sorted([b.size for b in self.blocks if b.free], reverse=True)[:10],
        }
        self.events.append((t, "oom", size, tensor_id))
        return False

    def free(self, tensor_id, t):
        for b in self.blocks:
            if b.tensor_id == tensor_id and not b.free:
                b.free = True
                b.tensor_id = None
                self.events.append((t, "free", b.size, tensor_id))
                return

    def snapshot(self):
        return {"reserved": self.reserved, "in_use": sum(b.size for b in self.blocks if not b.free),
                "free_cached": sum(b.size for b in self.blocks if b.free),
                "n_blocks": len(self.blocks),
                "largest_free": max([b.size for b in self.blocks if b.free] + [self.pool - self.reserved]),
                "fragmentation_ratio": round(1 - (max([b.size for b in self.blocks if b.free] + [1]))
                                             / max(sum(b.size for b in self.blocks if b.free), 1), 3)}
