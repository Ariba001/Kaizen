# Kaizen course plan

Goal: go from zero to **AI engineering and software engineering**, with every
idea shown as a moving picture of real code.

Status: section 1 and the NumPy, pandas, Matplotlib and maths chapters are built.
Machine learning and scikit-learn are built (levels 52 to 70).
The first half of PyTorch and deep learning is built (levels 71 to 78). Its second
half is next: more optimisers, `nn.Module`, dropout and normalisation, Dataset and
DataLoader, CNNs, RNNs, embeddings, save and load, and the digits project.
Everything else is planned.

Every level keeps the same five stages: Learn, Watch, Predict, Fix, Write.
Every chapter ends with a **project** that joins its levels together.
The numbers in brackets are planned levels. They may change as we build.

## Section 1. Foundations (23, built)

Python basics, data structures, Linux.

## Section 2. Python for data and AI (42)

| Chapter | What it teaches | The picture |
|---|---|---|
| **NumPy** (8) | arrays and shape; dtypes; indexing and slicing; boolean masks; whole-array maths; broadcasting; axis (sum, mean); reshape, transpose, matrix multiply; random numbers. *Project: photo filter* | a coloured grid; the picked cells light up; a small array stretches to fit a big one |
| **pandas** (8) | Series and DataFrame; selecting with loc and iloc; filtering; new columns; missing data; groupby; merge; pivot and dates. *Project: clean a messy shop file* | table rows fly into groups, or join with another table |
| **Matplotlib** (5) | figure and axes; line, scatter, bar, histogram; labels and legend; subplots; choosing an honest chart. *Project: tell a story in 4 charts* | the real chart grows line by line |
| **scikit-learn** (8) | fit and predict; train/test split; scaling; categories to numbers; pipelines; cross-validation; metrics; tuning; data leakage. *Project: predict house prices* | dots, and the model's line moving between them |
| **PyTorch** (8) | tensors; autograd; loss; optimiser; the training loop; nn.Module; Dataset and DataLoader; save and load. *Project: read handwritten digits* | the graph of sums, with gradients flowing backwards |
| **TensorFlow and Keras** (5) | tensors and GradientTape; Sequential; compile, fit, evaluate; the functional API; callbacks and overfitting. *Project: the same digits, compared with PyTorch* | layers as blocks, with the shape on every arrow |

This section teaches the **tools**. Section 3 explains **why they work**.

## Section 3. AI, machine learning and reinforcement learning (45)

| Chapter | What it teaches | The picture |
|---|---|---|
| **The maths you need** (7) | vectors and dot product; matrices as movements; slopes; the chain rule; probability; Bayes, mean and spread | arrows that stretch and turn; a ball on a slope |
| **Machine learning** (11) | linear regression; gradient descent; logistic regression; overfitting and regularisation; k-nearest neighbours; naive Bayes; trees; forests and boosting; support vector machines; k-means and PCA | each one learning live on the same dots |
| **Deep learning** (9) | one neuron; layers; backpropagation by hand; activations; optimisers; dropout and normalisation; CNNs; RNNs; embeddings | a network whose wires get thicker as it learns |
| **LLMs and AI engineering** (10) | tokens; attention; a tiny transformer from scratch; sampling and temperature; prompts and structured output; RAG and vector search; tools and agents; evals; fine-tuning with LoRA; cost, speed, safety and guardrails | the attention heat map; an agent choosing its next step |
| **Reinforcement learning** (8) | states, actions, rewards; explore or exploit; the Bellman equation; Q-learning; DQN; policy gradient; actor-critic; PPO and how RLHF uses it | Byte learning its way through a maze, with the Q-table filling in |

## Section 4. Relational databases (12)

Tables, rows and keys; SELECT and WHERE; ORDER BY and LIMIT; INSERT, UPDATE and
DELETE; GROUP BY and HAVING; inner and left joins; subqueries and WITH; window
functions; designing tables (one-to-many, many-to-many) and normal forms;
indexes and query plans; transactions and ACID; using a database safely from
Python (SQL injection). *Project: the database for a small shop.*

Picture: rows matching up across two tables, and an index jumping straight to a row.

## Section 5. Web (22)

| Chapter | What it teaches |
|---|---|
| **HTML** (5) | tags and nesting; links and images; lists and tables; forms; meaning and accessibility |
| **CSS** (7) | selectors; which rule wins; the box model; colours and units; flexbox; grid; phones and animation |
| **JavaScript** (10) | values and functions; arrays and objects; the DOM; events; map and filter; closures; promises and async; fetch; modules; errors. *Project: a to-do app* |

Picture: the live page beside the tree of tags. For JavaScript, also the queue of
waiting jobs (the event loop).

## Section 6. Software engineering (10, suggested)

Git; testing; debugging; clean code and refactoring; design patterns; REST APIs;
security and logins; Docker; automatic checks and deployment; system design
(caches, queues, scaling). *Final project: an AI app with a web page, an API, a
database, a model, and tests.*

## The order

    Foundations -> NumPy, pandas, Matplotlib -> Maths -> scikit-learn + Machine learning
                -> PyTorch + Deep learning -> Keras -> LLMs -> RL
    Foundations -> Databases -> Web -> Software engineering -> Final project

The list on the left keeps the sections above. The "next level" button follows
this order, so you never meet a tool before the idea behind it.

## How it will be built

The one idea stays: run the real code, save a snapshot at every step, play it
back. Each subject needs its own snapshot and its own picture:

| Subject | A snapshot holds | New part |
|---|---|---|
| NumPy, PyTorch, TensorFlow | shape, type, values, gradients | an array drawer |
| pandas, SQL | tables, and which rows matched | a table drawer |
| Matplotlib | the chart so far | show the real chart |
| Machine learning, RL | the model after each round of training | dots, networks, mazes |
| SQL | the tables after each statement | a SQLite recorder |
| JavaScript | variables, the page, waiting jobs | a Node recorder |
| HTML and CSS | the page and its tree | a locked preview frame |

## Technology

| Choose | Why |
|---|---|
| A private `libs` folder made with `uv`, with fixed versions | nothing on the computer changes, and the versions can't break each other |
| NumPy below 2.5 | TensorFlow 2.22.1 crashes with NumPy 2.6 (tested) |
| Pre-compiled libraries | PyTorch starts in 2 seconds, not 5 (tested) |
| A helper that has the big library loaded already | should remove most of that wait. Not built or tested yet |
| SQLite first, PostgreSQL later | SQLite is already inside Python; nothing to install |
| Node's own debugger for JavaScript | already installed; no extra packages |
| CodeMirror for the editor | colours, brackets and completion |
| Canvas for big pictures, SVG for small ones | SVG gets slow with thousands of shapes |

Not chosen: React (the pages are small, and plain JavaScript is what section 5
teaches). Pyodide, which runs Python in the browser, is the way to turn this into
a public website later, but its package list has no PyTorch or TensorFlow.

## Sources for the topics

- NumPy: https://numpy.org/doc/stable/user/absolute_beginners.html
- pandas: https://pandas.pydata.org/docs/user_guide/10min.html
- Matplotlib: https://matplotlib.org/stable/users/explain/quick_start.html
- scikit-learn: https://scikit-learn.org/stable/user_guide.html
- PyTorch: https://docs.pytorch.org/tutorials/beginner/basics/intro.html
- Keras: https://keras.io/keras_3/
- Machine learning: Stanford CS229, https://cs229.stanford.edu
- LLMs: https://huggingface.co/learn/llm-course/chapter1/1
- AI engineering: https://www.kdnuggets.com/the-roadmap-to-becoming-an-llm-engineer-in-2026
- Reinforcement learning: https://huggingface.co/learn/deep-rl-course/unit0/introduction
- Databases: CMU 15-445, https://15445.courses.cs.cmu.edu/spring2023/syllabus.html
  and https://www.postgresql.org/docs/current/tutorial.html
- Web: https://developer.mozilla.org/en-US/docs/Learn_web_development/Core
- Software engineering: ACM CS2023, https://csed.acm.org/wp-content/uploads/2025/11/CS2023-Report.htm
