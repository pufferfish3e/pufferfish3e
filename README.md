<div align="center">

<img src="assets/banner.svg?v=2" width="100%" alt="Kendrick, applied AI and analytics, Singapore Polytechnic"/>

[**pufferfishe.dev**](https://pufferfishe.dev)

<a href="https://www.linkedin.com/in/kendrickslamat"><img src="assets/icons/linkedin.svg" width="44" alt="LinkedIn"/></a>&nbsp;
<a href="https://t.me/mambuwu"><img src="assets/icons/telegram.svg" width="44" alt="Telegram"/></a>&nbsp;
<a href="https://instagram.com/mambuwu"><img src="assets/icons/instagram.svg" width="44" alt="Instagram"/></a>

</div>

<div align="center"><img src="assets/divider.svg" width="92%" alt=""/></div>

## About me

<img align="right" src="assets/data-analysis.gif" width="300" alt="animated illustration of a person working through analytics dashboards"/>

Hi, I'm Kendrick. I study Applied AI and Analytics at Singapore Polytechnic.

**What I do, in one line:** I teach computers to learn from examples, then build the apps that let people use what they learned.

- **Right now:** training game-playing agents and image-making models
- **Looking for:** machine learning engineering internships in 2027
- **Also building:** full-stack web apps and tools that feel like toys
- **Off the keyboard:** Minecraft, badminton, sleep

<br clear="right"/>

### How I build an ML project

I follow the same simple routine on every project, so I can trust the results.

```mermaid
flowchart LR
    A["Ask a clear question"] --> B["Look closely at the data"]
    B --> C["Build a simple first try"]
    C --> D["Change one thing at a time"]
    D --> E["Test on data the model has never seen"]
    E --> F["Report what worked and what didn't"]
```

> **In plain words:** a model is a program that learns patterns from examples, the way you learn to spot a dog after seeing lots of dogs. I always keep some examples hidden from the model and use them as the final test. That's how I know it really learned, and didn't just memorise the answers.

<div align="center"><img src="assets/divider.svg" width="92%" alt=""/></div>

## Highlights

- **Percepta:** 1st place (Beginner) at BuildingBloCS 2025, with a model that spots hazards from a wearable camera
- **Fallback:** co-founder and CTO. Our fall-detection prototype won Best in Theme and Crowd Favourite at strAIght Up!
- **Reinforcement learning:** 3rd place in an RL coding contest where agents played Pong against each other

<div align="center"><img src="assets/divider.svg" width="92%" alt=""/></div>

## Projects

<div align="center">

<a href="https://github.com/pufferfish3e/st1504-ca2"><img src="assets/projects/st1504-ca2.svg?v=6" width="49%" alt="st1504-ca2: conditional VAE vs DCGAN on CIFAR-10, plus DQN variants for pendulum control"/></a>
<a href="https://github.com/pufferfish3e/airhockey-rl"><img src="assets/projects/airhockey-rl.svg?v=6" width="49%" alt="airhockey-rl: PPO air hockey agents in a custom Gymnasium environment"/></a>

<a href="https://github.com/pufferfish3e/b25_hackathon"><img src="assets/projects/b25_hackathon.svg?v=6" width="49%" alt="b25_hackathon: Percepta, a hazard-detection CNN for a wearable camera"/></a>
<a href="https://github.com/pufferfish3e/supervised-learning"><img src="assets/projects/supervised-learning.svg?v=6" width="49%" alt="supervised-learning: fault detection and house-price prediction with scikit-learn"/></a>

</div>

### Air hockey agent ([airhockey-rl](https://github.com/pufferfish3e/airhockey-rl))

<img align="right" src="https://raw.githubusercontent.com/pufferfish3e/airhockey-rl/main/results/demo.gif" width="280" alt="the trained agent (red) playing air hockey against a scripted bot (blue)"/>

**In plain words:** I built an air hockey game and let a computer player learn by playing it over and over. It gets a small reward for good moves and a penalty for bad ones, and slowly works out how to win. It now beats a hand-written bot in 59% of games and almost never loses to it.

```mermaid
flowchart LR
    A["Agent looks at the table"] --> B["Agent moves its paddle"]
    B --> C["The game reacts"]
    C --> D["Agent gets a reward or a penalty"]
    D --> A
```

<details>
<summary><b>Under the hood</b></summary>

- **PPO** (Stable-Baselines3) in a custom **Gymnasium** environment
- Mirrored observations, so one policy plays both sides of the table
- 300-game benchmark per pairing on held-out seeds, Elo 1554 across the round-robin
- Ablations showed that feature choice mattered more than reward design

</details>

<br clear="right"/>

### Image makers and a balancing pendulum ([st1504-ca2](https://github.com/pufferfish3e/st1504-ca2))

**In plain words:** I trained two programs to draw tiny pictures of things like cats, cars and planes, then measured which one drew better. I also trained a program to swing a pendulum up and keep it balanced, even when gravity changes.

<details>
<summary><b>Under the hood</b></summary>

- **Conditional VAE vs conditional DCGAN** on CIFAR-10 in PyTorch. The GAN scored better (FID 122.7 vs 179.7)
- **DQN, Double DQN and Dueling DQN** on Gymnasium's Pendulum-v1, tested at four gravity settings
- Baseline first, then one controlled experiment at a time, with negative results reported honestly

</details>

### Percepta, the hazard spotter ([b25_hackathon](https://github.com/pufferfish3e/b25_hackathon))

**In plain words:** a small camera you wear looks at the path ahead. Our model sorts what it sees into 11 kinds of hazards, so the wearer can be warned in time.

<details>
<summary><b>Under the hood</b></summary>

- An 11-class **CNN** image classifier, trained in Python
- A **Next.js** frontend to show the results

</details>

### Spotting broken machines ([supervised-learning](https://github.com/pufferfish3e/supervised-learning))

**In plain words:** factory machines send readings like temperature and speed. Only about 3 in 100 are faulty, so the hard part is not missing them. My model catches 95% of faulty machines in data it has never seen. A second study predicts house prices.

<details>
<summary><b>Under the hood</b></summary>

- **scikit-learn** pipelines with SMOTE-NC for the class imbalance, all fitted inside cross-validation folds so nothing leaks
- Random Forest: fault recall 0.95 and F1 0.90 on a test set used once
- Gradient Boosting on log-price for the house-price study, R² 0.57

</details>

<div align="center"><img src="assets/divider.svg" width="92%" alt=""/></div>

## Tech stack

<div align="center">

<img src="https://go-skill-icons.vercel.app/api/icons?i=python,pytorch,tensorflow,sklearn,pandas,jupyter,docker,aws,typescript,react,nextjs,git&theme=dark" alt="Python, PyTorch, TensorFlow, scikit-learn, pandas, Jupyter, Docker, AWS, TypeScript, React, Next.js, Git"/>

</div>

| What I use it for | Tools |
|---|---|
| Training models | PyTorch, TensorFlow, scikit-learn, Stable-Baselines3 |
| Working with data | pandas, NumPy, Jupyter, SQL |
| Building apps | TypeScript, React, Next.js, Flask |
| Shipping | Git, Docker, AWS, Vercel |

## GitHub stats

<div align="center">

<a href="https://github.com/pufferfish3e"><img src="assets/stats.svg?v=2" width="49%" alt="GitHub activity: commits, pull requests, repositories and followers"/></a>
<a href="https://github.com/pufferfish3e?tab=repositories"><img src="assets/langs.svg?v=2" width="49%" alt="most used languages across my repositories"/></a>

<br/><br/>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/pufferfish3e/pufferfish3e/output/snake-dark.svg"/>
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/pufferfish3e/pufferfish3e/output/snake.svg"/>
  <img alt="a snake eating my contribution graph" src="https://raw.githubusercontent.com/pufferfish3e/pufferfish3e/output/snake.svg" width="100%"/>
</picture>

</div>

<div align="center"><img src="assets/divider.svg" width="92%" alt=""/></div>

<div align="center">

## Let's talk

Open to 2027 machine learning engineering internships, collaborations and good conversations.

[**Say hi on LinkedIn**](https://www.linkedin.com/in/kendrickslamat)

<br/>

<img src="assets/ocean.svg?v=2" width="100%" alt="an animated ocean tank with swaying seaweed, bubbles, a shoal of fish, a peeking creeper, and a pufferfish that puffs up"/>

</div>
