<script lang="ts">
  import places from '../lib/places.json';
  import { stopOf, stops } from '../lib/ground';

  /** The walk from above, north up, with a beam that shows where you stand and look. */
  let { current, heading, onpick }: { current: string; heading: number; onpick: (id: string) => void } = $props();

  const blocks = Object.entries(places).map(([id, { outline }]) => ({
    id,
    points: outline.map(([x, y]) => `${x},${-y}`).join(' '),
    x: outline.reduce((sum, [x]) => sum + x, 0) / outline.length,
    y: -outline.reduce((sum, [, y]) => sum + y, 0) / outline.length,
  }));
  const path = stops.map(({ at }) => `${at[0]},${-at[1]}`).join(' ');
  const you = $derived(stopOf(current)!.at);
  const cone = $derived.by(() => {
    const at = (turn: number) => `${(you[0] + Math.cos(heading + turn) * 26).toFixed(1)},${(-you[1] + Math.sin(heading + turn) * 26).toFixed(1)}`;
    return `M${you[0]},${-you[1]}L${at(-0.5)}A26,26 0 0 1 ${at(0.5)}Z`;
  });
</script>

<!-- The same stops are links in the menu, for keyboards and screen readers. -->
<svg viewBox="-98 -78 146 106" aria-hidden="true">
  {#each blocks as { id, points, x, y } (id)}
    <polygon {points} />
    {#if id !== 'Club'}<text {x} y={y + 3}>{id}</text>{/if}
  {/each}
  <polyline points={path} />
  <path class="cone" d={cone} />
  {#each stops as { id, at } (id)}
    <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
    <g class:on={id === current} onclick={() => onpick(id)}>
      <circle class="reach" cx={at[0]} cy={-at[1]} r="6" />
      <circle cx={at[0]} cy={-at[1]} r={id === current ? 4 : 2.4} />
    </g>
  {/each}
</svg>

<style>
  svg {
    display: block;
    width: 100%;
    user-select: none;
  }
  polygon {
    fill: var(--quiet);
    fill-opacity: 0.75;
  }
  text {
    fill: var(--bg);
    font-family: var(--font-sign);
    font-size: 9px;
    font-weight: 600;
    text-anchor: middle;
    pointer-events: none;
  }
  polyline {
    fill: none;
    stroke: var(--gold);
    stroke-width: 1.2;
    stroke-dasharray: 2.5 2;
  }
  .cone {
    fill: var(--color-lamp);
    fill-opacity: 0.5;
    pointer-events: none;
  }
  g {
    cursor: pointer;
  }
  circle {
    fill: var(--ink);
  }
  .reach {
    fill: transparent;
  }
  .on circle:not(.reach) {
    fill: var(--color-lamp);
    stroke: var(--on-lamp);
    stroke-width: 1.4;
  }
</style>
