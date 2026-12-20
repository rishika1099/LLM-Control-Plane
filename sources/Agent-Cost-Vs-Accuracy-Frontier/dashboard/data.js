window.PLANNER = {
  "generated": "2026-08-23T18:45:31Z",
  "runtime_seconds": 193.6,
  "n_problems": 16,
  "architectures": {
    "direct": {
      "accuracy": 0.125,
      "avg_tokens": 67.7,
      "total_tokens": 1083,
      "success_per_1k_tokens": 1.8467,
      "accuracy_per_dollar": 3077.87,
      "on_frontier": true
    },
    "cot": {
      "accuracy": 0.4375,
      "avg_tokens": 235.4,
      "total_tokens": 3766,
      "success_per_1k_tokens": 1.8587,
      "accuracy_per_dollar": 3097.89,
      "on_frontier": true
    },
    "self-consistency": {
      "accuracy": 0.8125,
      "avg_tokens": 1107.0,
      "total_tokens": 17712,
      "success_per_1k_tokens": 0.734,
      "accuracy_per_dollar": 1223.28,
      "on_frontier": true
    },
    "plan-execute": {
      "accuracy": 0.6875,
      "avg_tokens": 348.8,
      "total_tokens": 5580,
      "success_per_1k_tokens": 1.9713,
      "accuracy_per_dollar": 3285.54,
      "on_frontier": true
    }
  },
  "frontier": [
    "direct",
    "cot",
    "plan-execute",
    "self-consistency"
  ],
  "best_efficiency": "plan-execute",
  "records": [
    {
      "architecture": "direct",
      "question": "A shop sells notebooks at 3 for $7. How many dollars for 12 ",
      "correct": false,
      "tokens": 62
    },
    {
      "architecture": "direct",
      "question": "Maria has 4 shelves with 15 books each. She removes 22 books",
      "correct": false,
      "tokens": 65
    },
    {
      "architecture": "direct",
      "question": "A cyclist rides 18 km/h for 2.5 hours, then 12 km/h for 1 ho",
      "correct": false,
      "tokens": 71
    },
    {
      "architecture": "direct",
      "question": "A tank holds 240 litres and fills at 8 litres/min but leaks ",
      "correct": false,
      "tokens": 68
    },
    {
      "architecture": "direct",
      "question": "Tickets cost $12 each, or $50 for a group of 5. A class of 2",
      "correct": false,
      "tokens": 74
    },
    {
      "architecture": "direct",
      "question": "A recipe needs 3 eggs per batch. How many eggs for 9 batches",
      "correct": false,
      "tokens": 65
    },
    {
      "architecture": "direct",
      "question": "A rectangle is 14 by 9. A square of side 6 is cut out. Remai",
      "correct": false,
      "tokens": 65
    },
    {
      "architecture": "direct",
      "question": "A worker earns $16/hour for 38 hours plus $24/hour for 5 ove",
      "correct": true,
      "tokens": 71
    },
    {
      "architecture": "direct",
      "question": "A bus seats 42. A school of 275 students needs buses. How ma",
      "correct": false,
      "tokens": 63
    },
    {
      "architecture": "direct",
      "question": "A jar has 120 marbles: 1/4 red, 1/3 blue, rest green. How ma",
      "correct": false,
      "tokens": 71
    },
    {
      "architecture": "direct",
      "question": "A phone is $540 after a 10% discount. What was the original ",
      "correct": true,
      "tokens": 66
    },
    {
      "architecture": "direct",
      "question": "Sam saves $18/week for 6 weeks, then spends $40. How many do",
      "correct": false,
      "tokens": 65
    },
    {
      "architecture": "direct",
      "question": "A garden path is 3 m wide around a 10 by 8 lawn. Area of the",
      "correct": false,
      "tokens": 68
    },
    {
      "architecture": "direct",
      "question": "A book has 360 pages. Ana reads 40 pages/day for 5 days, the",
      "correct": false,
      "tokens": 73
    },
    {
      "architecture": "direct",
      "question": "Three friends split a $138 bill; one pays double the other t",
      "correct": false,
      "tokens": 67
    },
    {
      "architecture": "direct",
      "question": "A factory makes 250 widgets/hour with 8% defective. How many",
      "correct": false,
      "tokens": 69
    },
    {
      "architecture": "cot",
      "question": "A shop sells notebooks at 3 for $7. How many dollars for 12 ",
      "correct": true,
      "tokens": 274
    },
    {
      "architecture": "cot",
      "question": "Maria has 4 shelves with 15 books each. She removes 22 books",
      "correct": true,
      "tokens": 135
    },
    {
      "architecture": "cot",
      "question": "A cyclist rides 18 km/h for 2.5 hours, then 12 km/h for 1 ho",
      "correct": false,
      "tokens": 367
    },
    {
      "architecture": "cot",
      "question": "A tank holds 240 litres and fills at 8 litres/min but leaks ",
      "correct": true,
      "tokens": 285
    },
    {
      "architecture": "cot",
      "question": "Tickets cost $12 each, or $50 for a group of 5. A class of 2",
      "correct": false,
      "tokens": 76
    },
    {
      "architecture": "cot",
      "question": "A recipe needs 3 eggs per batch. How many eggs for 9 batches",
      "correct": false,
      "tokens": 66
    },
    {
      "architecture": "cot",
      "question": "A rectangle is 14 by 9. A square of side 6 is cut out. Remai",
      "correct": true,
      "tokens": 269
    },
    {
      "architecture": "cot",
      "question": "A worker earns $16/hour for 38 hours plus $24/hour for 5 ove",
      "correct": false,
      "tokens": 220
    },
    {
      "architecture": "cot",
      "question": "A bus seats 42. A school of 275 students needs buses. How ma",
      "correct": true,
      "tokens": 135
    },
    {
      "architecture": "cot",
      "question": "A jar has 120 marbles: 1/4 red, 1/3 blue, rest green. How ma",
      "correct": true,
      "tokens": 196
    },
    {
      "architecture": "cot",
      "question": "A phone is $540 after a 10% discount. What was the original ",
      "correct": false,
      "tokens": 229
    },
    {
      "architecture": "cot",
      "question": "Sam saves $18/week for 6 weeks, then spends $40. How many do",
      "correct": true,
      "tokens": 136
    },
    {
      "architecture": "cot",
      "question": "A garden path is 3 m wide around a 10 by 8 lawn. Area of the",
      "correct": false,
      "tokens": 364
    },
    {
      "architecture": "cot",
      "question": "A book has 360 pages. Ana reads 40 pages/day for 5 days, the",
      "correct": false,
      "tokens": 369
    },
    {
      "architecture": "cot",
      "question": "Three friends split a $138 bill; one pays double the other t",
      "correct": false,
      "tokens": 363
    },
    {
      "architecture": "cot",
      "question": "A factory makes 250 widgets/hour with 8% defective. How many",
      "correct": false,
      "tokens": 282
    },
    {
      "architecture": "self-consistency",
      "question": "A shop sells notebooks at 3 for $7. How many dollars for 12 ",
      "correct": true,
      "tokens": 1039
    },
    {
      "architecture": "self-consistency",
      "question": "Maria has 4 shelves with 15 books each. She removes 22 books",
      "correct": true,
      "tokens": 804
    },
    {
      "architecture": "self-consistency",
      "question": "A cyclist rides 18 km/h for 2.5 hours, then 12 km/h for 1 ho",
      "correct": true,
      "tokens": 1275
    },
    {
      "architecture": "self-consistency",
      "question": "A tank holds 240 litres and fills at 8 litres/min but leaks ",
      "correct": true,
      "tokens": 1212
    },
    {
      "architecture": "self-consistency",
      "question": "Tickets cost $12 each, or $50 for a group of 5. A class of 2",
      "correct": false,
      "tokens": 434
    },
    {
      "architecture": "self-consistency",
      "question": "A recipe needs 3 eggs per batch. How many eggs for 9 batches",
      "correct": true,
      "tokens": 443
    },
    {
      "architecture": "self-consistency",
      "question": "A rectangle is 14 by 9. A square of side 6 is cut out. Remai",
      "correct": true,
      "tokens": 1376
    },
    {
      "architecture": "self-consistency",
      "question": "A worker earns $16/hour for 38 hours plus $24/hour for 5 ove",
      "correct": true,
      "tokens": 1221
    },
    {
      "architecture": "self-consistency",
      "question": "A bus seats 42. A school of 275 students needs buses. How ma",
      "correct": true,
      "tokens": 729
    },
    {
      "architecture": "self-consistency",
      "question": "A jar has 120 marbles: 1/4 red, 1/3 blue, rest green. How ma",
      "correct": true,
      "tokens": 1142
    },
    {
      "architecture": "self-consistency",
      "question": "A phone is $540 after a 10% discount. What was the original ",
      "correct": true,
      "tokens": 1237
    },
    {
      "architecture": "self-consistency",
      "question": "Sam saves $18/week for 6 weeks, then spends $40. How many do",
      "correct": true,
      "tokens": 878
    },
    {
      "architecture": "self-consistency",
      "question": "A garden path is 3 m wide around a 10 by 8 lawn. Area of the",
      "correct": false,
      "tokens": 1687
    },
    {
      "architecture": "self-consistency",
      "question": "A book has 360 pages. Ana reads 40 pages/day for 5 days, the",
      "correct": true,
      "tokens": 1489
    },
    {
      "architecture": "self-consistency",
      "question": "Three friends split a $138 bill; one pays double the other t",
      "correct": true,
      "tokens": 1494
    },
    {
      "architecture": "self-consistency",
      "question": "A factory makes 250 widgets/hour with 8% defective. How many",
      "correct": false,
      "tokens": 1252
    },
    {
      "architecture": "plan-execute",
      "question": "A shop sells notebooks at 3 for $7. How many dollars for 12 ",
      "correct": true,
      "tokens": 269
    },
    {
      "architecture": "plan-execute",
      "question": "Maria has 4 shelves with 15 books each. She removes 22 books",
      "correct": true,
      "tokens": 233
    },
    {
      "architecture": "plan-execute",
      "question": "A cyclist rides 18 km/h for 2.5 hours, then 12 km/h for 1 ho",
      "correct": true,
      "tokens": 439
    },
    {
      "architecture": "plan-execute",
      "question": "A tank holds 240 litres and fills at 8 litres/min but leaks ",
      "correct": true,
      "tokens": 468
    },
    {
      "architecture": "plan-execute",
      "question": "Tickets cost $12 each, or $50 for a group of 5. A class of 2",
      "correct": false,
      "tokens": 282
    },
    {
      "architecture": "plan-execute",
      "question": "A recipe needs 3 eggs per batch. How many eggs for 9 batches",
      "correct": true,
      "tokens": 249
    },
    {
      "architecture": "plan-execute",
      "question": "A rectangle is 14 by 9. A square of side 6 is cut out. Remai",
      "correct": true,
      "tokens": 295
    },
    {
      "architecture": "plan-execute",
      "question": "A worker earns $16/hour for 38 hours plus $24/hour for 5 ove",
      "correct": false,
      "tokens": 255
    },
    {
      "architecture": "plan-execute",
      "question": "A bus seats 42. A school of 275 students needs buses. How ma",
      "correct": false,
      "tokens": 318
    },
    {
      "architecture": "plan-execute",
      "question": "A jar has 120 marbles: 1/4 red, 1/3 blue, rest green. How ma",
      "correct": true,
      "tokens": 354
    },
    {
      "architecture": "plan-execute",
      "question": "A phone is $540 after a 10% discount. What was the original ",
      "correct": true,
      "tokens": 435
    },
    {
      "architecture": "plan-execute",
      "question": "Sam saves $18/week for 6 weeks, then spends $40. How many do",
      "correct": true,
      "tokens": 244
    },
    {
      "architecture": "plan-execute",
      "question": "A garden path is 3 m wide around a 10 by 8 lawn. Area of the",
      "correct": false,
      "tokens": 507
    },
    {
      "architecture": "plan-execute",
      "question": "A book has 360 pages. Ana reads 40 pages/day for 5 days, the",
      "correct": false,
      "tokens": 274
    },
    {
      "architecture": "plan-execute",
      "question": "Three friends split a $138 bill; one pays double the other t",
      "correct": true,
      "tokens": 500
    },
    {
      "architecture": "plan-execute",
      "question": "A factory makes 250 widgets/hour with 8% defective. How many",
      "correct": true,
      "tokens": 458
    }
  ]
};
