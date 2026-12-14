// Two Berkay snakes on one year. Black eats the top half and rides the
// top edge; white eats the bottom half and rides the bottom edge.
// Bands do not share a cell, so the bodies never cross.

const { readFileSync, writeFileSync } = require('fs');
const { join } = require('path');
const snake = require('./generate-snake');

const LEVEL = {
  NONE: 0,
  FIRST_QUARTILE: 1,
  SECOND_QUARTILE: 2,
  THIRD_QUARTILE: 3,
  FOURTH_QUARTILE: 4,
};

// Official contribution-graph ramps. Light and dark are separate files
// because a README image follows GitHub's theme fragment, not a media query.
const THEMES = {
  light: ['#ebedf0', '#9be9a8', '#40c463', '#30a14e', '#216e39'],
  dark: ['#161b22', '#0e4429', '#006d32', '#26a641', '#39d353'],
};
const BLACK = '#1a1714';
const WHITE = '#ffffff';

function gridFromPayload(payload) {
  const weeks = payload.data.user.contributionsCollection.contributionCalendar.weeks;
  return weeks.map((week) => {
    const row = Array(7).fill(0);
    for (const day of week.contributionDays) {
      const dow = new Date(`${day.date}T00:00:00Z`).getUTCDay();
      row[dow] = LEVEL[day.contributionLevel] ?? 0;
    }
    return row;
  });
}

function foodCount(grid, owns) {
  let n = 0;
  for (const col of grid) {
    for (let r = 0; r < col.length; r++) if (owns(r) && col[r] > 0) n++;
  }
  return n;
}

function cellLayer(grid, black, white, palette) {
  const { CELL, MARGIN, STEP, PAD_TOP, PAD_LEFT } = snake;
  const cx = (c) => MARGIN + c * STEP + CELL / 2;
  const cy = (r) => MARGIN + r * STEP + CELL / 2;
  let markup = '';
  let style = '';
  let id = 0;
  const POP_DUR_SEC = 0.4;

  for (let c = 0; c < grid.length; c++) {
    for (let r = 0; r < 7; r++) {
      const level = grid[c][r];
      if (level == null) continue;
      const x = c + PAD_LEFT;
      const y = r + PAD_TOP;
      const px = (cx(x) - CELL / 2).toFixed(1);
      const py = (cy(y) - CELL / 2).toFixed(1);
      const empty = palette[0];
      const color = palette[level];
      if (level === 0) {
        markup += `<use href="#cs" x="${px}" y="${py}" fill="${empty}"/>`;
        continue;
      }
      const owner = r <= 3 ? black : white;
      const key = `${x},${y}`;
      if (!owner.eatenIndexOf.has(key) || !owner.revealIndexOf.has(key)) {
        markup += `<use href="#cs" x="${px}" y="${py}" fill="${color}"/>`;
        continue;
      }
      const tEaten = (owner.eatenIndexOf.get(key) / owner.lastIdx) * 100;
      const tReveal = (owner.revealIndexOf.get(key) / owner.lastIdx) * 100;
      const name = `eat${id++}`;
      const eps = 0.03;
      const popPct = (POP_DUR_SEC / owner.totalDuration) * 100;
      const growPct = popPct * (2 / 3);
      style += `@keyframes ${name}{`
        + `0%{fill:${color};opacity:1;transform:scale(1);}`
        + `${tEaten.toFixed(2)}%{fill:${color};opacity:1;transform:scale(1);}`
        + `${(tEaten + eps).toFixed(2)}%{fill:${empty};opacity:1;transform:scale(1);}`
        + `${tReveal.toFixed(2)}%{fill:${empty};opacity:1;transform:scale(1);}`
        + `${(tReveal + eps).toFixed(2)}%{fill:${color};opacity:0;transform:scale(0.2);}`
        + `${Math.min(100, tReveal + eps + growPct).toFixed(2)}%{fill:${color};opacity:1;transform:scale(1.12);}`
        + `${Math.min(100, tReveal + eps + popPct).toFixed(2)}%{fill:${color};opacity:1;transform:scale(1);}`
        + `100%{fill:${color};opacity:1;transform:scale(1);}}`;
      markup += `<use href="#cs" x="${px}" y="${py}" style="animation:${name} ${owner.totalDuration.toFixed(2)}s linear infinite;transform-box:view-box;transform-origin:${cx(x).toFixed(1)}px ${cy(y).toFixed(1)}px;"/>`;
    }
  }
  return { markup, style };
}

function render(grid, name) {
  const palette = THEMES[name];
  const blackGrid = grid.map((col) => col.map((level, r) => (r <= 3 ? level : 0)));
  const whiteGrid = grid.map((col) => col.map((level, r) => (r >= 4 ? level : 0)));
  // Head and tail stay close to the body color. The old 0.4/0.6 spread
  // turned the black snake brown on a dark page and the white snake gray
  // on a light page, so the pair no longer matched across themes.
  const shade = { skipCells: true, parts: true, headLighten: 0.16, tailDarken: 0.14 };

  const black = snake.buildSvg(blackGrid, { base: BLACK }, 1, {
    ...shade,
    id: 'b',
    shadow: name === 'dark' ? '0 0 1.3px rgba(255,255,255,0.9)' : '',
    solve: { edge: 'top', band: { min: 0, max: 3 } },
  });
  const white = snake.buildSvg(whiteGrid, { base: WHITE }, 1, {
    ...shade,
    id: 'w',
    shadow: name === 'light' ? '0 0 1.3px rgba(27,31,35,0.7)' : '',
    solve: { edge: 'bottom', band: { min: 4, max: 6 } },
  });

  const blackFood = foodCount(grid, (r) => r <= 3);
  const whiteFood = foodCount(grid, (r) => r >= 4);
  if (black.eatenCount !== blackFood || white.eatenCount !== whiteFood) {
    throw new Error(
      `snakes left food behind: black ${black.eatenCount}/${blackFood}, white ${white.eatenCount}/${whiteFood}`,
    );
  }

  const cells = cellLayer(grid, black, white, palette);
  const { CELL } = snake;
  return {
    eaten: black.eatenCount + white.eatenCount,
    svg: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${black.W.toFixed(1)} ${black.H.toFixed(1)}" width="100%" height="100%">
  <defs><rect id="cs" width="${CELL}" height="${CELL}" rx="2.4"/><style>${black.style}${white.style}${cells.style}</style></defs>
  ${cells.markup}
  <g transform="translate(${black.originPx.toFixed(2)},${black.originPy.toFixed(2)})">${black.segments}</g>
  <g transform="translate(${white.originPx.toFixed(2)},${white.originPy.toFixed(2)})">${white.segments}</g>
</svg>`,
  };
}

async function main() {
  const arg = process.argv[2];
  const grid = arg
    ? gridFromPayload(JSON.parse(readFileSync(arg, 'utf8')))
    : await snake.fetchCalendar(process.env.GITHUB_REPOSITORY_OWNER || 'Hehua-Fan', process.env.GITHUB_TOKEN);

  for (const name of Object.keys(THEMES)) {
    const { svg, eaten } = render(grid, name);
    if (eaten < 50) throw new Error(`calendar looks public-only (${eaten} food cells)`);
    const out = join(__dirname, '..', 'assets', `snake-${name}.svg`);
    writeFileSync(out, svg);
    console.log(`wrote assets/snake-${name}.svg — ${grid.length} weeks, ${eaten} food`);
  }
}

if (require.main === module) {
  main().catch((err) => {
    console.error(err);
    process.exit(1);
  });
}

module.exports = { render };
