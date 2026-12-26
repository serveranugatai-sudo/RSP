<script lang="ts">
  import { flat, middleOf, rooms, type Spot } from '../lib/flat';

  /** The flat's plan, north up, with a beam that shows where you stand and look. */
  let { current, heading, onpick }: { current: string; heading: number; onpick: (id: string) => void } = $props();

  const on = ([x, y]: Spot): Spot => [flat.middle[0] - x, flat.middle[1] - y];
  const rect = ([x1, x2, y1, y2]: number[]) => ({ x: flat.middle[0] - x2, y: flat.middle[1] - y2, width: x2 - x1, height: y2 - y1 });
  const you = $derived(on(rooms.find((room) => room.id === current)?.at ?? middleOf(rooms[0])));
  const cone = $derived.by(() => {
    const at = (turn: number) => `${(you[0] + Math.cos(heading + turn) * 46).toFixed(1)},${(you[1] + Math.sin(heading + turn) * 46).toFixed(1)}`;
    return `M${you.map((n) => n.toFixed(1))}L${at(-0.5)}A46,46 0 0 1 ${at(0.5)}Z`;
  });
</script>

<!-- The same rooms are links in the menu, for keyboards and screen readers. -->
<svg viewBox="-124 -103 244 206" aria-hidden="true">
  {#each [...flat.outline, ...flat.balconies] as area}<rect class="wall" {...rect(area)} />{/each}
  {#each rooms as { id, area } (id)}
    <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
    <g class:on={id === current} onclick={() => onpick(id)}>
      {#each area as part}<rect {...rect(part)} />{/each}
    </g>
  {/each}
  <path class="cone" d={cone} />
  <circle cx={you[0]} cy={you[1]} r="6.5" />
</svg>

<style>
  svg {
    display: block;
    width: 100%;
    user-select: none;
  }
  .wall {
    fill: var(--quiet);
    stroke: var(--quiet);
    stroke-width: 2;
  }
  g {
    fill: var(--raised);
    cursor: pointer;
    transition: fill 150ms ease-out;
  }
  g:hover {
    fill: var(--line);
  }
  g.on {
    fill: color-mix(in oklab, var(--color-lamp) 55%, var(--bg));
  }
  .cone {
    fill: var(--color-lamp);
    fill-opacity: 0.6;
    pointer-events: none;
  }
  circle {
    fill: var(--color-lamp);
    stroke: var(--on-lamp);
    stroke-width: 2.5;
    pointer-events: none;
  }
</style>
