window.AMBIG = {
  "generated": "2026-08-23T19:01:00Z",
  "runtime_seconds": 86.8,
  "n_questions": 30,
  "n_ambiguous": 15,
  "detection": {
    "auc": 0.9044,
    "threshold": 0.2,
    "accuracy": 0.8667
  },
  "mean_entropy_ambiguous": 0.6287,
  "mean_entropy_clear": 0.0569,
  "mean_entropy_reduction": 0.0811,
  "rows": [
    {
      "question": "When was the president born?",
      "ambiguous": true,
      "axis": "which president / which country",
      "entropy": 0.7185,
      "n_clusters": 5,
      "clusters": {
        "num:14": 2,
        "num:12": 1,
        "num:4": 1,
        "num:1946": 3,
        "num:9": 1
      },
      "answers": [
        "The president was born on August 14, 1946.",
        "February 12, 1923.",
        "November 4, 1923.",
        "The president was born on August 14, 1929."
      ],
      "resolved_question": "When was the president you are referring to born?",
      "clarifying_question": "Could you specify which president you are asking about?",
      "entropy_after": 0.5833,
      "entropy_reduction": 0.1352
    },
    {
      "question": "How tall is the tower?",
      "ambiguous": true,
      "axis": "which tower",
      "entropy": 0.9167,
      "n_clusters": 7,
      "clusters": {
        "num:75": 2,
        "num:280": 1,
        "num:46": 1,
        "no specific height is": 1,
        "num:400": 1,
        "num:102": 1,
        "num:85": 1
      },
      "answers": [
        "75 meters.",
        "280 feet.",
        "46 meters.",
        "75 meters."
      ],
      "resolved_question": "How tall is the tower you are referring to?",
      "clarifying_question": "Could you specify the height of the tower you are referring to?",
      "entropy_after": 0.8019,
      "entropy_reduction": 0.1148
    },
    {
      "question": "Who wrote the book?",
      "ambiguous": true,
      "axis": "which book",
      "entropy": 0.3181,
      "n_clusters": 2,
      "clusters": {
        "jk rowling": 5,
        "jk rowling wrote the": 3
      },
      "answers": [
        "J.K. Rowling",
        "J.K. Rowling wrote the Harry Potter book series.",
        "J.K. Rowling wrote the book.",
        "J.K. Rowling."
      ],
      "resolved_question": "Who wrote the book \"To Kill a Mockingbird\"?",
      "clarifying_question": "Who wrote the book \"To Kill a Mockingbird\"?",
      "entropy_after": 0.1812,
      "entropy_reduction": 0.1369
    },
    {
      "question": "What is the capital?",
      "ambiguous": true,
      "axis": "capital of what",
      "entropy": 0.75,
      "n_clusters": 5,
      "clusters": {
        "capital is the city": 2,
        "washington dc": 2,
        "capital": 1,
        "none": 1,
        "capital is a city": 2
      },
      "answers": [
        "The capital is the city or district with the highest political authority.",
        "Washington DC.",
        "The capital.",
        "Washington D.C."
      ],
      "resolved_question": "What is the capital of the country you are referring to?",
      "clarifying_question": "Is the capital of the country you are referring to the city you are asking about?",
      "entropy_after": 0.6667,
      "entropy_reduction": 0.0833
    },
    {
      "question": "How far is the airport?",
      "ambiguous": true,
      "axis": "from where / which airport",
      "entropy": 1.0,
      "n_clusters": 8,
      "clusters": {
        "num:5": 1,
        "depends on the airport": 1,
        "distance depends on the": 1,
        "distance varies typically measured": 1,
        "distance varies its best": 1,
        "distance varies usually measured": 1,
        "num:10": 1,
        "distance varies please provide": 1
      },
      "answers": [
        "5 miles.",
        "Depends on the airport and location.",
        "The distance depends on the location.",
        "Distance varies, typically measured in miles or kilometers."
      ],
      "resolved_question": "How far is the airport from my location?",
      "clarifying_question": "Could you please specify the airport name so I can provide the correct distance?",
      "entropy_after": 0.7185,
      "entropy_reduction": 0.2815
    },
    {
      "question": "What year did the war end?",
      "ambiguous": true,
      "axis": "which war",
      "entropy": 0.2704,
      "n_clusters": 2,
      "clusters": {
        "num:1945": 6,
        "num:1918": 2
      },
      "answers": [
        "1945.",
        "1918",
        "1945",
        "1945"
      ],
      "resolved_question": "Which specific war did you mean to ask about?",
      "clarifying_question": "Which specific war are you referring to?",
      "entropy_after": 0.5833,
      "entropy_reduction": -0.3129
    },
    {
      "question": "How much does the phone cost?",
      "ambiguous": true,
      "axis": "which phone",
      "entropy": 0.7185,
      "n_clusters": 5,
      "clusters": {
        "cost varies based on": 2,
        "exact cost varies you": 1,
        "cost varies depending on": 3,
        "num:99.99": 1,
        "exact cost varies by": 1
      },
      "answers": [
        "The cost varies based on the model and features.",
        "The exact cost varies; you may need to search for the specific model.",
        "The cost varies depending on the specific phone.",
        "\\$99.99."
      ],
      "resolved_question": "How much does the phone cost, including accessories?",
      "clarifying_question": "Could you please specify whether you are asking about the cost of the phone itself or the cost of the accessories?",
      "entropy_after": 0.8333,
      "entropy_reduction": -0.1148
    },
    {
      "question": "Who won the championship?",
      "ambiguous": true,
      "axis": "which sport / which year",
      "entropy": 0.8019,
      "n_clusters": 6,
      "clusters": {
        "question isnt clear what": 1,
        "sorry no specific championship": 1,
        "i dont have enough": 1,
        "raymond floyd": 1,
        "winner is not specified": 3,
        "andy murray": 1
      },
      "answers": [
        "The question isn't clear. What championship?",
        "Sorry, no specific championship winner is mentioned.",
        "I don't have enough information to answer your question.",
        "Raymond Floyd."
      ],
      "resolved_question": "Which specific championship are you referring to?",
      "clarifying_question": "Which specific championship are you referring to?",
      "entropy_after": 0.7185,
      "entropy_reduction": 0.0834
    },
    {
      "question": "What is the population?",
      "ambiguous": true,
      "axis": "of what place / which year",
      "entropy": 0.9167,
      "n_clusters": 7,
      "clusters": {
        "im sorry as an": 1,
        "population is not specified": 2,
        "num:5728000": 1,
        "population is unspecified": 1,
        "no specific population figure": 1,
        "population is specific to": 1,
        "population varies": 1
      },
      "answers": [
        "I'm sorry, as an AI language model, I do not have the specific population data for most locations. Please provide",
        "The population is not specified in your question.",
        "5,728,000",
        "The population is not specified in the question."
      ],
      "resolved_question": "What is the current population of the place you are referring to?",
      "clarifying_question": "What is the current population of the place you are referring to?",
      "entropy_after": 0.3538,
      "entropy_reduction": 0.5629
    },
    {
      "question": "When is the meeting?",
      "ambiguous": true,
      "axis": "which meeting",
      "entropy": 0.4685,
      "n_clusters": 3,
      "clusters": {
        "num:2": 4,
        "im sorry but you": 3,
        "num:3": 1
      },
      "answers": [
        "The meeting is at 2 PM.",
        "The meeting is scheduled for 2 PM.",
        "I'm sorry, but you haven't provided any context or information to answer the question.",
        "I'm sorry, but you haven't provided any context to answer your question. Please give me more information."
      ],
      "resolved_question": "Could you please specify the time of the meeting?",
      "clarifying_question": "Could you please specify the time of the meeting?",
      "entropy_after": 0.8333,
      "entropy_reduction": -0.3648
    },
    {
      "question": "What language do they speak there?",
      "ambiguous": true,
      "axis": "where is 'there'",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "english": 8
      },
      "answers": [
        "English.",
        "English.",
        "English.",
        "English."
      ]
    },
    {
      "question": "How long is the flight?",
      "ambiguous": true,
      "axis": "between which cities",
      "entropy": 0.9167,
      "n_clusters": 7,
      "clusters": {
        "num:2": 1,
        "time varies please check": 1,
        "num:8": 1,
        "num:3": 2,
        "duration of the flight": 1,
        "flight duration can vary": 1,
        "num:7": 1
      },
      "answers": [
        "2 hours 25 minutes.",
        "Time varies, please check the specific flight details.",
        "8 hours.",
        "3 hours 15 minutes."
      ],
      "resolved_question": "How long is the flight duration?",
      "clarifying_question": "How long is the flight duration?",
      "entropy_after": 0.7185,
      "entropy_reduction": 0.1982
    },
    {
      "question": "What is the temperature today?",
      "ambiguous": true,
      "axis": "in which location",
      "entropy": 0.8333,
      "n_clusters": 6,
      "clusters": {
        "im not sure about": 1,
        "im sorry i dont": 2,
        "im sorry as an": 1,
        "sorry no current temperature": 1,
        "i dont have realtime": 2,
        "im unable to provide": 1
      },
      "answers": [
        "I'm not sure about the current temperature, please check your local weather source.",
        "I'm sorry, I don't have real-time information. Please check a reliable source for current temperature.",
        "I'm sorry, as an AI, I don't have real-time access to current weather data. You can check your",
        "Sorry, no current temperature data available. Check local weather updates for more information."
      ],
      "resolved_question": "What is the temperature today in your location?",
      "clarifying_question": "What specific temperature are you interested in today?",
      "entropy_after": 0.7185,
      "entropy_reduction": 0.1148
    },
    {
      "question": "Who is the CEO?",
      "ambiguous": true,
      "axis": "of which company",
      "entropy": 0.8019,
      "n_clusters": 6,
      "clusters": {
        "lowpressure situations you may": 1,
        "ceo is the chief": 3,
        "ceo chief executive officer": 1,
        "im sorry but im": 1,
        "ceo can be anyone": 1,
        "im sorry i dont": 1
      },
      "answers": [
        "In low-pressure situations, you may think \"who cares?\".",
        "The CEO is the chief executive officer.",
        "The CEO is the chief executive officer.",
        "The CEO (Chief Executive Officer) is the head of the company."
      ],
      "resolved_question": "Who is the CEO of the company you are referring to?",
      "clarifying_question": "Who is the CEO of the company you are referring to?",
      "entropy_after": 0.6667,
      "entropy_reduction": 0.1352
    },
    {
      "question": "What is the exchange rate?",
      "ambiguous": true,
      "axis": "between which currencies",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "exchange rate is the": 8
      },
      "answers": [
        "The exchange rate is the conversion of one currency into another.",
        "The exchange rate is the value of one currency expressed in terms of another currency.",
        "The exchange rate is the value of one currency in terms of another.",
        "The exchange rate is the value of one currency in terms of another."
      ]
    },
    {
      "question": "What is the capital of France?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "paris": 8
      },
      "answers": [
        "Paris.",
        "Paris",
        "Paris",
        "Paris."
      ]
    },
    {
      "question": "How many continents are there on Earth?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "num:7": 8
      },
      "answers": [
        "7",
        "7",
        "7",
        "7"
      ]
    },
    {
      "question": "What is the chemical symbol for gold?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "au": 8
      },
      "answers": [
        "Au",
        "Au",
        "Au",
        "Au"
      ]
    },
    {
      "question": "In what year did World War II end?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "num:1945": 8
      },
      "answers": [
        "1945",
        "1945",
        "1945",
        "1945"
      ]
    },
    {
      "question": "What is the boiling point of water at sea level in Celsius?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "num:100": 8
      },
      "answers": [
        "100\u00b0C",
        "100\u00b0C",
        "100\u00b0C",
        "100\u00b0C"
      ]
    },
    {
      "question": "Who wrote the novel Pride and Prejudice?",
      "ambiguous": false,
      "axis": "",
      "entropy": 0.1812,
      "n_clusters": 2,
      "clusters": {
        "jane austen": 7,
        "jane austen wrote the": 1
      },
      "answers": [
        "Jane Austen",
        "Jane Austen",
        "Jane Austen",
        "Jane Austen"
      ]
    },
    {
      "question": "How many sides does a hexagon have?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "num:6": 8
      },
      "answers": [
        "6",
        "6.",
        "6",
        "6"
      ]
    },
    {
      "question": "What is the square root of 144?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "num:12": 8
      },
      "answers": [
        "12",
        "12",
        "12",
        "12"
      ]
    },
    {
      "question": "What planet is known as the Red Planet?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "mars": 8
      },
      "answers": [
        "Mars",
        "Mars",
        "Mars",
        "Mars"
      ]
    },
    {
      "question": "What is the largest ocean on Earth?",
      "ambiguous": false,
      "axis": "",
      "entropy": 0.3181,
      "n_clusters": 2,
      "clusters": {
        "atlantic ocean": 3,
        "largest ocean on earth": 5
      },
      "answers": [
        "Atlantic Ocean.",
        "Atlantic Ocean.",
        "The largest ocean on Earth is the Pacific Ocean.",
        "Atlantic Ocean"
      ],
      "resolved_question": "What is the largest ocean on Earth?",
      "clarifying_question": "Which one is the largest ocean on Earth?",
      "entropy_after": 0.3538,
      "entropy_reduction": -0.0357
    },
    {
      "question": "How many days are in a leap year?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "num:366": 8
      },
      "answers": [
        "366 days.",
        "366 days.",
        "366",
        "366 days."
      ]
    },
    {
      "question": "What gas do plants absorb from the atmosphere for photosynthesis?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "carbon dioxide": 8
      },
      "answers": [
        "Carbon dioxide.",
        "Carbon dioxide.",
        "Carbon dioxide.",
        "Carbon dioxide."
      ]
    },
    {
      "question": "What is the freezing point of water in Fahrenheit?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "num:32": 8
      },
      "answers": [
        "32\u00b0F",
        "32\u00b0F",
        "32\u00b0F",
        "32\u00b0F"
      ]
    },
    {
      "question": "Who painted the Mona Lisa?",
      "ambiguous": false,
      "axis": "",
      "entropy": -0.0,
      "n_clusters": 1,
      "clusters": {
        "leonardo da vinci": 8
      },
      "answers": [
        "Leonardo da Vinci",
        "Leonardo da Vinci",
        "Leonardo da Vinci",
        "Leonardo da Vinci"
      ]
    },
    {
      "question": "What is the speed of light in a vacuum in metres per second?",
      "ambiguous": false,
      "axis": "",
      "entropy": 0.3538,
      "n_clusters": 3,
      "clusters": {
        "num:300000000": 1,
        "num:299792458": 6,
        "num:3": 1
      },
      "answers": [
        "300,000,000",
        "299,792,458 m/s",
        "299792458.",
        "299,792,458 m/s"
      ],
      "resolved_question": "What is the speed of light in a vacuum?",
      "clarifying_question": "What is the speed of light in a vacuum?",
      "entropy_after": 0.3538,
      "entropy_reduction": 0.0
    }
  ]
};
