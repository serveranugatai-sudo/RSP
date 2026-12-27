<script lang="ts">
  import { clockText, nameAt } from '../lib/day';
  import type { Daylight } from '../lib/daylight.svelte';

  interface Props {
    day: Daylight;
    hidden?: boolean;
    /** Called when someone is about to move the sun. */
    onready?(): void;
  }
  let { day, hidden = false, onready }: Props = $props();

  const words = $derived(`${clockText(day.time)}, ${nameAt(day.time, day.sun)}`);
  /** The bar's colours: night at both ends, the sun's hours in between. */
  const track = $derived.by(() => {
    const [rise, set] = day.sun;
    const stops: [number, string][] = [
      [rise - 1.1, '#241d1a'], [rise - 0.3, '#7a5a55'], [rise + 0.2, '#f0a070'], [rise + 1.6, '#f3d9a4'], [12, '#f6ead2'],
      [set - 1.6, '#f3d9a4'], [set - 0.2, '#ee8a4e'], [set + 0.4, '#7d5350'], [set + 1.1, '#241d1a'],
    ];
    return `linear-gradient(90deg, ${stops.map(([at, color]) => `${color} ${((at / 24) * 100).toFixed(1)}%`).join(', ')})`;
  });
</script>

<div class="sun" class:invisible={hidden}>
  <p class="clock"><strong>{clockText(day.time)}</strong><span>{nameAt(day.time, day.sun)}</span></p>
  <div class="bar">
    <input
      type="range"
      min="0"
      max="1439"
      step="1"
      aria-label="Time of day"
      aria-valuetext={words}
      style:--track={track}
      value={Math.floor(day.time * 60)}
      oninput={(e) => (day.picked = e.currentTarget.valueAsNumber / 60)}
      onpointerenter={onready}
      onpointerdown={onready}
      onfocus={onready}
    />
    <div class="ends" aria-hidden="true">
      <span style:left="{(day.sun[0] / 24) * 100}%">Sunrise</span>
      <span style:left="{(day.sun[1] / 24) * 100}%">Sunset</span>
    </div>
  </div>
  <button type="button" class="now" aria-pressed={day.picked === null} onclick={() => (day.picked = null)}>{day.picked === null ? 'Live' : 'Now'}</button>
</div>

<style>
  .sun {
    display: grid;
    grid-template-columns: max-content 1fr auto;
    align-items: center;
    gap: 0.9rem;
    transition: background-color 500ms ease-out;
  }
  .clock {
    min-width: 5.6rem;
    white-space: nowrap;
    color: var(--quiet);
    font-size: 0.875rem;
    line-height: 1.2;
  }
  .clock strong {
    display: block;
    color: var(--ink);
    font-size: 1.375rem;
    line-height: 1;
    font-variant-numeric: tabular-nums;
  }
  .now {
    min-width: 3.5rem;
    min-height: 2.5rem;
    padding: 0 0.75rem;
    border-radius: 2rem;
    background: var(--gold);
    color: var(--on-lamp);
    font-size: 0.9375rem;
    font-weight: 500;
    white-space: nowrap;
    cursor: pointer;
  }
  .now[aria-pressed='true'] {
    background: none;
    padding-inline: 0;
    color: var(--quiet);
    font-weight: 400;
    text-align: right;
    cursor: default;
  }
  .now[aria-pressed='true']::before {
    content: '';
    display: inline-block;
    width: 0.5rem;
    height: 0.5rem;
    margin-right: 0.4rem;
    border-radius: 50%;
    background: #2f9e6e;
  }
  .sun input {
    display: block;
    width: 100%;
    height: 2rem;
    margin: 0;
    appearance: none;
    background: none;
    cursor: pointer;
    touch-action: none;
  }
  .sun input::-webkit-slider-runnable-track {
    height: 0.5rem;
    border-radius: 0.3rem;
    background: var(--track);
    box-shadow: 0 0 0 1px var(--line);
  }
  .sun input::-moz-range-track {
    height: 0.5rem;
    border-radius: 0.3rem;
    background: var(--track);
    box-shadow: 0 0 0 1px var(--line);
  }
  .sun input::-webkit-slider-thumb {
    appearance: none;
    width: 1.5rem;
    height: 1.5rem;
    margin-top: -0.5rem;
    border: 3px solid var(--bg);
    border-radius: 50%;
    background: var(--color-lamp);
    box-shadow: 0 0 0 1.5px var(--ink);
  }
  .sun input::-moz-range-thumb {
    box-sizing: border-box;
    width: 1.5rem;
    height: 1.5rem;
    border: 3px solid var(--bg);
    border-radius: 50%;
    background: var(--color-lamp);
    box-shadow: 0 0 0 1.5px var(--ink);
  }
  .ends {
    position: relative;
    height: 1rem;
    margin-top: -0.35rem;
    font-size: 0.8125rem;
    line-height: 1;
    color: var(--quiet);
  }
  .ends span {
    position: absolute;
    translate: -50%;
  }

  /* On a wide screen the bar floats over the picture. The page says where. */
  @media (min-width: 1024px), (min-width: 640px) and (max-height: 540px) {
    .sun {
      padding: 0.5rem 1rem 0.4rem;
      border-radius: 1.1rem;
      background: var(--glass);
      -webkit-backdrop-filter: var(--frost);
      backdrop-filter: var(--frost);
      box-shadow: var(--rim);
    }
    .clock,
    .ends,
    .now[aria-pressed='true'] {
      color: var(--mist);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .sun {
      transition: none;
    }
  }
</style>
