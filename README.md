<div align="center">

<a href="https://mussolini-dev.github.io/nullfang-studio/"><img width="100%" alt="Echo PT-BR by Nullfang: the Echo cast posing together" src="./assets/96674bb2-c2aa-4767-ab79-a6c46408a4a4.png"></a>

<h1>We localize furry visual novels.<br>Stories with teeth.</h1>

<a href="https://mussolini-dev.github.io/nullfang-studio/"><img height="56" alt="Visit the site" src="./assets/site-en.svg"></a>
&nbsp;
<a href="./README.pt-BR.md"><img height="56" alt="Ler em português" src="./assets/lang-pt.svg"></a>

</div>

<br>

<img width="100%" alt="" src="./assets/teeth.svg">

## Projects

<!-- PROJECTS -->

No translations announced yet. The first one will show up here.

<!-- /PROJECTS -->

<img width="100%" alt="" src="./assets/teeth.svg">

## Members

| Member | Role |
| :-- | :-- |
| [Mussolini](https://github.com/mussolini-dev) | Founder. Direction and localization |

## Found a mistake?

A typo, a strange line or a broken link: [open an issue](https://github.com/mussolini-dev/nullfang-studio/issues/new) and say where it is. A screenshot helps.

<details>
<summary>How this repository works</summary>

<br>

| File | What it does |
| :-- | :-- |
| `index.html` | The studio site |
| `projects.json` | Every project and its line counts |
| `scripts/progress.py` | Draws the progress cards and updates this page |
| `assets/` | Banner, buttons and progress cards |

To add a project, put a block like this inside the brackets in `projects.json`. The percentages are worked out and this page is updated automatically.

```json
{
  "id": "short-name",
  "title": "Game title",
  "game": "https://link-to-the-original-game",
  "download": "",
  "routes": [
    { "name": "Prologue", "lines": 1000, "translated": 250, "reviewed": 0 }
  ]
}
```

</details>

---

<div align="center">

All works belong to their respective creators.

</div>
