<script lang="ts">
  import type { Camera } from '../lib/camera';
  import grounds from '../lib/grounds.json';
  import places from '../lib/outlines.json';

  /** The blocks from above, north up, with a beam that shows where the picture is taken from. */
  let { current, pointed, camera, onpoint, onpick }: {
    current: string | null;
    pointed: string | null;
    camera: Camera;
    onpoint: (id: string | null) => void;
    onpick: (id: string) => void;
  } = $props();

  const MIDDLE = [-20, 2];
  const RIM = 104;
  const REACH = 84;
  const line = (points: number[][]) => points.map(([x, y]) => `${x - MIDDLE[0]},${MIDDLE[1] - y}`).join(' ');
  const blocks = Object.entries(places).map(([id, { outline }]) => ({
    id,
    points: line(outline),
    x: outline.reduce((sum, [x]) => sum + x, 0) / outline.length - MIDDLE[0],
    y: MIDDLE[1] - outline.reduce((sum, [, y]) => sum + y, 0) / outline.length,
  }));

  /** Cameras stand further out than the map reaches, so the beam starts at its rim. */
  const beam = $derived.by(() => {
    let [x, y] = [camera.eye[0] - MIDDLE[0], MIDDLE[1] - camera.eye[1]];
    const far = Math.hypot(x, y);
    if (far > RIM - 8) [x, y] = [(x / far) * (RIM - 8), (y / far) * (RIM - 8)];
    const way = Math.atan2(-camera.forward[1], camera.forward[0]);
    const at = (turn: number) => `${(x + Math.cos(way + turn) * REACH).toFixed(1)},${(y + Math.sin(way + turn) * REACH).toFixed(1)}`;
    return { x, y, cone: `M${x.toFixed(1)},${y.toFixed(1)}L${at(-0.42)}A${REACH},${REACH} 0 0 1 ${at(0.42)}Z` };
  });
</script>

<!-- The same places are links in the menu, for keyboards and screen readers. -->
<svg class="map" viewBox="-112 -112 224 224" aria-hidden="true">
  <circle class="ground" r="110" />
  <polygon class="site" points={line(grounds.site)} />
  <polygon class="temple" points={line(grounds.temple)} />
  <polygon class="pool" points={line(grounds.pool)} />
  <path class="cone" d={beam.cone} />
  {#each blocks as { id, points, x, y } (id)}
    <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
    <g class:on={current === id} class:hot={pointed === id} onclick={() => onpick(id)} onpointerenter={() => onpoint(id)} onpointerleave={() => onpoint(null)}>
      <polygon {points} />
      {#if id !== 'Club'}<text {x} y={y + 5.5}>{id}</text>{/if}
    </g>
  {/each}
  {#each Object.entries(grounds.gates) as [gate, [x, y]] (gate)}
    <g class="gate"><circle cx={x - MIDDLE[0]} cy={MIDDLE[1] - y} r="7" /><text x={x - MIDDLE[0]} y={MIDDLE[1] - y + 4}>{gate}</text></g>
  {/each}
  <circle class="eye" cx={beam.x} cy={beam.y} r="6" />
  <text class="north" y="-92">N</text>
</svg>

<style>
  .map {
    display: block;
    width: 100%;
    user-select: none;
  }
  .ground {
    fill: none;
  }
  .cone {
    fill: var(--color-lamp);
    fill-opacity: 0.5;
  }
  .eye {
    fill: var(--color-lamp);
    stroke: var(--on-lamp);
    stroke-width: 2.5;
  }
  g {
    cursor: pointer;
  }
  polygon {
    fill: var(--quiet);
    stroke: var(--bg);
    stroke-width: 2;
    transition: fill 150ms ease-out;
  }
  .site {
    fill: var(--ink);
    fill-opacity: 0.12;
    stroke: none;
  }
  .temple {
    fill: var(--color-lamp);
    stroke: none;
  }
  .pool {
    fill: #4aa7c4;
    stroke: none;
  }
  .gate {
    pointer-events: none;
  }
  .gate circle {
    fill: var(--color-lamp);
  }
  .gate text {
    font-size: 11px;
  }
  .hot polygon {
    fill: var(--ink);
  }
  .on polygon {
    fill: var(--color-lamp);
    stroke: var(--on-lamp);
  }
  text {
    fill: var(--bg);
    font-family: var(--font-sign);
    font-size: 17px;
    font-weight: 600;
    text-anchor: middle;
    pointer-events: none;
  }
  .on text {
    fill: var(--on-lamp);
  }
  .north {
    fill: var(--quiet);
    font-size: 15px;
  }
</style>
