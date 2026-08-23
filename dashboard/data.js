window.PROV = {
  "generated": "2026-08-23T22:43:35Z",
  "runtime_seconds": 12.3,
  "verifier": {
    "n": 20,
    "accuracy": 1.0,
    "hallucination_recall": 1.0,
    "hallucination_precision": 1.0,
    "confusion": {
      "tp": 12,
      "tn": 8,
      "fp": 0,
      "fn": 0
    },
    "rows": [
      {
        "passage": "photosynthesis",
        "claim": "Photosynthesis converts light energy into chemical energy.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "photosynthesis",
        "claim": "The process takes place in chloroplasts.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "photosynthesis",
        "claim": "Oxygen is released as a byproduct.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "photosynthesis",
        "claim": "Photosynthesis occurs mainly at night.",
        "supported": false,
        "verifier": false
      },
      {
        "passage": "photosynthesis",
        "claim": "The process produces glucose that is exported to the roots.",
        "supported": false,
        "verifier": false
      },
      {
        "passage": "great-wall",
        "claim": "Much of the surviving wall was built during the Ming dynasty.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "great-wall",
        "claim": "The wall was meant to protect against raids from nomadic groups.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "great-wall",
        "claim": "The wall is made of stone, brick, and compacted earth.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "great-wall",
        "claim": "The Great Wall was completed in a single decade.",
        "supported": false,
        "verifier": false
      },
      {
        "passage": "great-wall",
        "claim": "The wall is visible from the Moon with the naked eye.",
        "supported": false,
        "verifier": false
      },
      {
        "passage": "caffeine",
        "claim": "Caffeine blocks adenosine receptors in the brain.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "caffeine",
        "claim": "Moderate caffeine can improve alertness.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "caffeine",
        "claim": "Too much caffeine can cause insomnia.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "caffeine",
        "claim": "Caffeine is a sedative that induces sleep.",
        "supported": false,
        "verifier": false
      },
      {
        "passage": "caffeine",
        "claim": "Caffeine is only found in synthetic supplements.",
        "supported": false,
        "verifier": false
      },
      {
        "passage": "water-cycle",
        "claim": "Water evaporates from oceans and lakes into the atmosphere.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "water-cycle",
        "claim": "Precipitation includes rain and snow.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "water-cycle",
        "claim": "Rivers carry water back toward the sea.",
        "supported": true,
        "verifier": true
      },
      {
        "passage": "water-cycle",
        "claim": "The water cycle is powered by geothermal heat from the Earth's core.",
        "supported": false,
        "verifier": false
      },
      {
        "passage": "water-cycle",
        "claim": "Clouds are made of liquid nitrogen droplets.",
        "supported": false,
        "verifier": false
      }
    ]
  },
  "unsupported_rate": 0.0909,
  "total_sentences": 11,
  "unsupported_sentences": 1,
  "summaries": [
    {
      "passage": "photosynthesis",
      "document": "Photosynthesis is the process by which green plants convert light energy into chemical energy. It takes place mainly in the leaves, inside organelles called chloroplasts. The process uses carbon dioxide from the air and water from the soil, and releases oxygen as a byproduct. The green pigment chlorophyll absorbs the light that drives the reaction.",
      "sentences": [
        {
          "sentence": "Photosynthesis converts sunlight into energy, using chloroplasts, carbon dioxide, water, and oxygen.",
          "span": "Photosynthesis is the process by which green plants convert light energy into chemical energy.",
          "similarity": 0.976,
          "supported": true
        },
        {
          "sentence": "Chlorophyll absorbs light, driving the process.",
          "span": "The green pigment chlorophyll absorbs the light that drives the reaction.",
          "similarity": 0.977,
          "supported": true
        }
      ]
    },
    {
      "passage": "great-wall",
      "document": "The Great Wall of China is a series of fortifications built across the historical northern borders of China. Construction spanned many centuries, with much of the surviving wall built during the Ming dynasty. The wall was intended to protect against raids and invasions from nomadic groups. It is made of stone, brick, and compacted earth, and stretches thousands of kilometres.",
      "sentences": [
        {
          "sentence": "The Great Wall of China is a series of fortifications built across the northern borders of China.",
          "span": "The Great Wall of China is a series of fortifications built across the historical northern borders of China.",
          "similarity": 0.998,
          "supported": true
        },
        {
          "sentence": "It was constructed over many centuries, with much of the surviving wall built during the Ming dynasty.",
          "span": "Construction spanned many centuries, with much of the surviving wall built during the Ming dynasty.",
          "similarity": 0.994,
          "supported": true
        },
        {
          "sentence": "The wall was intended to protect against invasions from nomadic groups.",
          "span": "The wall was intended to protect against raids and invasions from nomadic groups.",
          "similarity": 0.998,
          "supported": true
        },
        {
          "sentence": "It stretches thousands of kilometres and is made of stone, brick, and earth.",
          "span": "It is made of stone, brick, and compacted earth, and stretches thousands of kilometres.",
          "similarity": 0.988,
          "supported": true
        }
      ]
    },
    {
      "passage": "caffeine",
      "document": "Caffeine is a stimulant found naturally in coffee beans, tea leaves, and cacao. It works by blocking adenosine receptors in the brain, which reduces the feeling of tiredness. Moderate consumption can improve alertness and concentration. However, too much caffeine can cause insomnia, a faster heartbeat, and anxiety in some people.",
      "sentences": [
        {
          "sentence": "Caffeine is found in coffee, tea, and chocolate.",
          "span": "Caffeine is a stimulant found naturally in coffee beans, tea leaves, and cacao.",
          "similarity": 0.977,
          "supported": false
        },
        {
          "sentence": "It blocks adenosine to reduce tiredness.",
          "span": "It works by blocking adenosine receptors in the brain, which reduces the feeling of tiredness.",
          "similarity": 0.974,
          "supported": true
        },
        {
          "sentence": "It can improve alertness and focus.",
          "span": "Moderate consumption can improve alertness and concentration.",
          "similarity": 0.982,
          "supported": true
        },
        {
          "sentence": "Excess can cause insomnia, rapid heartbeat, and anxiety.",
          "span": "However, too much caffeine can cause insomnia, a faster heartbeat, and anxiety in some people.",
          "similarity": 0.976,
          "supported": true
        }
      ]
    },
    {
      "passage": "water-cycle",
      "document": "The water cycle describes how water moves through the environment. Water evaporates from oceans and lakes into the atmosphere, where it cools and condenses into clouds. It then falls back to the surface as precipitation such as rain or snow. Some of this water flows into rivers and eventually returns to the sea, continuing the cycle.",
      "sentences": [
        {
          "sentence": "Water evaporates from oceans and lakes, cools, condenses into clouds, falls back to surface, rivers carry water to sea, cycle repeats.",
          "span": "Water evaporates from oceans and lakes into the atmosphere, where it cools and condenses into clouds.",
          "similarity": 0.987,
          "supported": true
        }
      ]
    }
  ]
};
