<script lang="ts">
  import { onMount } from 'svelte';
  import { HOURS, toneAt } from '../lib/day';
  import { sceneUrl, scenes } from '../lib/guide';
  import project from '../lib/project.json';
  import { createRooms, type Rooms } from '../lib/rooms';
  import { placeAt } from '../lib/sky';
  import { createTurn, viewUrl, type Turn } from '../lib/turn';

  /** A film made of the finished pictures: it plays by itself, and stops wherever someone wants to look round. */
  const SMALL_SCREEN = '(max-width: 480px)';
  /** How far a scene pans, in radians, and how far the view from the air turns, as a share of a circle. */
  const PAN = 0.5;
  const ROUND = 0.09;
  const FADE = 550;
  const LAST = scenes.length - 1;
  const total = Math.round(scenes.reduce((sum, { long }) => sum + long, 0) / 60);

  let at = $state(0);
  /** The scene on screen; the captions follow it, not the one still loading. */
  let shown = $state(0);
  let playing = $state(false);
  let done = $state(0);
  let dark = $state(false);
  let slow = $state(false);
  let missing = $state(false);
  let skyReady = $state(false);
  let started = $state(false);
  let ended = $state(false);
  let canvas: HTMLCanvasElement;
  let skyCanvas: HTMLCanvasElement;
  let walk: Rooms | undefined;
  let sky: Turn | undefined;
  let reducedMotion = false;
  let trip = 0;

  const scene = $derived(scenes[shown]);
  const inAir = $derived(!scene.picture);
  const tone = $derived(toneAt(HOURS.indexOf(scene.hour)));
  const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
  const rate = (i: number) => (scenes[i].way * PAN) / scenes[i].long;

  /** Goes to a scene; the clock stands still until its picture is there. */
  async function show(to: number) {
    const mine = ++trip;
    const current = () => mine === trip;
    const next = scenes[to];
    at = to;
    done = 0;
    ended = false;
    missing = false;
    const late = setTimeout(() => current() && (slow = true), 1500);
    try {
      walk?.drift(0);
      const steps = next.near && shown === to - 1 && !reducedMotion && !dark;
      // Without motion the picture simply changes.
      const from = next.look - (reducedMotion ? 0 : (next.way * PAN) / 2);
      if (next.picture) {
        if (!steps && to !== shown) {
          dark = true;
          await wait(reducedMotion ? 0 : FADE);
          if (!current()) return;
        }
        let ok = await walk!.enter(next.picture, from, steps ? from : undefined, next.tilt);
        for (let again = 0; !ok && current(); again++) {
          // The connection dropped: ask again, and say so.
          missing = true;
          await wait(Math.min(2000 + again * 1000, 6000));
          if (current()) ok = await walk!.enter(next.picture, from, undefined, next.tilt);
        }
        if (!current()) return;
        walk!.show(true);
        sky?.rest();
      } else {
        sky?.stay();
        if (to !== shown) {
          dark = true;
          sky?.setMoment(HOURS.indexOf(next.hour));
          await wait(reducedMotion ? 0 : FADE);
          if (!current()) return;
        }
      }
      shown = to;
      dark = missing = false;
      if (next.picture && playing) walk!.drift(rate(to));
      const after = scenes[to + 1]?.picture;
      if (after) walk!.prepare([after]);
    } finally {
      clearTimeout(late);
      if (current()) slow = false;
    }
  }

  function play() {
    if (ended) return void (show(0), (playing = true));
    playing = true;
    if (at === shown && scene.picture) walk?.drift(rate(shown));
  }
  function pause() {
    playing = false;
    walk?.drift(0);
  }
  const toggle = () => (playing ? pause() : play());
  /** Choosing a scene keeps the film as it was: playing or paused. */
  const go = (to: number) => to >= 0 && to <= LAST && void show(to);

  function keys(event: KeyboardEvent) {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === 'ArrowRight') go(at + 1);
    else if (event.key === 'ArrowLeft') go(at - 1);
    else if (event.key === ' ' && !(event.target as HTMLElement).closest?.('a, button')) toggle();
    else return;
    event.preventDefault();
  }

  onMount(() => {
    const small = matchMedia(SMALL_SCREEN).matches;
    reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let last = 0;
    let request = 0;
    const step = (now: number) => {
      request = requestAnimationFrame(step);
      const dt = Math.min((now - last) / 1000, 0.1);
      last = now;
      if (!playing || dark || at !== shown || (inAir && !skyReady && !skyFailed)) return;
      const { long } = scenes[shown];
      if (inAir && !reducedMotion) sky?.turnBy((ROUND * dt) / long);
      done = Math.min(done + dt / long, 1);
      if (done < 1) return;
      if (shown < LAST) void show(shown + 1);
      else {
        ended = true;
        playing = false;
      }
    };
    let skyFailed = false;
    try {
      walk = createRooms({ canvas, url: sceneUrl, small, reducedMotion, onMove: () => {} });
    } catch (error) {
      console.error('Tour unavailable', error);
      missing = true;
      return;
    }
    try {
      sky = createTurn<string>({
        scene: 'sky',
        moment: HOURS.indexOf(scenes[0].hour),
        canvas: skyCanvas,
        small,
        reducedMotion,
        pick: placeAt,
        onHover: () => {},
        onSelect: (id) => location.assign(`/block/${id.toLowerCase()}/`),
        onReady: () => (skyReady = true),
        onError: () => {
          skyReady = false;
          skyFailed = true;
        },
      });
    } catch (error) {
      console.error('Turning view unavailable', error);
      skyFailed = true;
    }
    started = true;
    walk.prepare([scenes[1].picture!]);
    // Someone who asked for less motion starts it themselves.
    playing = !reducedMotion;
    last = performance.now();
    request = requestAnimationFrame(step);
    return () => {
      trip++;
      cancelAnimationFrame(request);
      walk?.destroy();
      sky?.destroy();
    };
  });
</script>

<svelte:window onkeydown={keys} />

<main class="page">
  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div class="stage" class:dark style:filter={tone} onpointerdown={() => playing && pause()} onwheel={() => playing && pause()}>
    <picture class:gone={!inAir}>
      <source media={SMALL_SCREEN} srcset={viewUrl(inAir ? scene.hour : 'forenoon', 'sky', 0, true)} />
      <img src={viewUrl(inAir ? scene.hour : 'forenoon', 'sky', 0, false)} alt="" width="1600" height="1000" />
    </picture>
    <canvas bind:this={canvas} class:on={!inAir} aria-hidden="true"></canvas>
    <canvas bind:this={skyCanvas} class:on={inAir && skyReady} aria-hidden="true"></canvas>
  </div>

  <header>
    <a class="back" href="/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg>All blocks</a>
    <p>Artist's impression</p>
  </header>

  <section class="film" aria-label="Guided tour">
    <div class="words" class:dark>
      <h1>{scene.title}</h1>
      <p aria-live="polite">{#if missing}Waiting for the connection…{:else}{scene.words}{/if}</p>
      {#if ended}
        <p class="ways">
          <a class="gold" href="/">Choose a block</a>
          <a class="plain" href="/tour/">Walk in at Gate 3</a>
        </p>
      {:else}
        <p class="ways"><a class="plain" href={scene.href}>{scene.link}<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" /></svg></a></p>
      {/if}
    </div>

    <div class="controls">
      <button type="button" class="play" disabled={!started} aria-label={ended ? 'Watch again' : playing ? 'Pause' : 'Play'} onclick={toggle}>
        <svg viewBox="0 0 24 24" aria-hidden="true">
          {#if ended}<path class="line" d="M19 12a7 7 0 1 1-2.2-5.1M19 3v4.5h-4.5" />{:else if playing}<path d="M7 5h3.6v14H7zM13.4 5H17v14h-3.6z" />{:else}<path d="M8 4.8v14.4L19.5 12z" />{/if}
        </svg>
      </button>
      <ol class:slow aria-label="{total} minutes, {scenes.length} scenes">
        {#each scenes as { id, title }, i (id)}
          <li><button type="button" aria-label="{i + 1}: {title}" aria-current={at === i ? 'step' : undefined} onclick={() => go(i)}><i style:scale="{i < at || ended ? 1 : i === at ? done : 0} 1"></i></button></li>
        {/each}
      </ol>
      <button type="button" class="skip" aria-label="Previous scene" disabled={at === 0} onclick={() => go(at - 1)}><svg viewBox="0 0 24 24" aria-hidden="true"><path class="line" d="M15 5l-7 7 7 7" /></svg></button>
      <button type="button" class="skip" aria-label="Next scene" disabled={at === LAST} onclick={() => go(at + 1)}><svg viewBox="0 0 24 24" aria-hidden="true"><path class="line" d="M9 5l7 7-7 7" /></svg></button>
    </div>
  </section>
</main>

<style>
  .page {
    --edge: clamp(0.9rem, 2.4dvh, 1.5rem);
    position: relative;
    height: 100dvh;
    min-height: 20rem;
    overflow: hidden;
    background: #0d0b09;
    color: #fff;
  }
  .stage,
  .stage canvas,
  .stage picture {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
  }
  .stage {
    transition: opacity 550ms ease-in-out;
  }
  .dark {
    opacity: 0;
  }
  .stage canvas {
    visibility: hidden;
    cursor: grab;
    touch-action: none;
  }
  .stage canvas.on {
    visibility: visible;
  }
  .stage canvas:active {
    cursor: grabbing;
  }
  img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }
  .gone {
    visibility: hidden;
  }
  /* Keeps the words readable over a bright lawn or a white wall. */
  .page::after {
    content: '';
    position: absolute;
    inset: auto 0 0;
    height: min(24rem, 62%);
    background: linear-gradient(#0d0b0900, #0d0b0999 45%, #0d0b09e0);
    pointer-events: none;
  }
  svg {
    width: 1.25rem;
    fill: currentColor;
  }
  .back svg,
  .ways svg,
  .line {
    fill: none;
    stroke: currentColor;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  header {
    position: absolute;
    z-index: 2;
    top: calc(var(--edge) + env(safe-area-inset-top));
    left: calc(var(--edge) + env(safe-area-inset-left));
    right: calc(var(--edge) + env(safe-area-inset-right));
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    pointer-events: none;
  }
  header p {
    font-size: 0.8125rem;
    text-shadow: 0 1px 8px #000c;
  }
  .back,
  .skip,
  .plain {
    background: var(--glass);
    -webkit-backdrop-filter: var(--frost);
    backdrop-filter: var(--frost);
    box-shadow: var(--rim);
    color: var(--ink);
  }
  .back {
    display: flex;
    align-items: center;
    gap: 0.25rem;
    min-height: 2.75rem;
    padding: 0 1rem 0 0.6rem;
    border-radius: 0.85rem;
    font-weight: 500;
    pointer-events: auto;
  }
  .film {
    position: absolute;
    z-index: 2;
    left: calc(var(--edge) + env(safe-area-inset-left));
    right: calc(var(--edge) + env(safe-area-inset-right));
    bottom: calc(var(--edge) + env(safe-area-inset-bottom));
    display: grid;
    gap: 1rem;
    pointer-events: none;
  }
  .film a,
  .film button {
    pointer-events: auto;
  }
  .words {
    max-width: 34rem;
    text-shadow: 0 1px 12px #000a;
    transition: opacity 400ms ease-out;
  }
  h1 {
    font-family: var(--font-sign);
    font-size: clamp(2.25rem, 1.6rem + 3vw, 4rem);
    line-height: 1;
    text-wrap: balance;
  }
  .words p {
    margin-top: 0.5rem;
    font-size: clamp(1rem, 0.95rem + 0.3vw, 1.1875rem);
    line-height: 1.4;
    text-wrap: balance;
  }
  .words .ways {
    display: flex;
    flex-wrap: wrap;
    gap: 0.6rem;
    margin-top: 0.9rem;
    text-shadow: none;
  }
  .plain,
  .gold {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    min-height: 2.75rem;
    padding: 0 1.1rem;
    border-radius: 0.85rem;
    font-size: 1rem;
    font-weight: 500;
  }
  .gold,
  .play {
    background: var(--gold);
    color: var(--on-lamp);
  }
  .controls {
    display: flex;
    align-items: center;
    gap: 0.6rem;
  }
  .play,
  .skip {
    flex: none;
    display: grid;
    place-items: center;
    width: 3rem;
    height: 3rem;
    border-radius: 50%;
    cursor: pointer;
  }
  .play svg {
    width: 1.5rem;
  }
  .play:hover,
  .gold:hover {
    filter: brightness(1.06);
  }
  .skip:hover,
  .back:hover,
  .plain:hover {
    background: #ffffff33;
  }
  .play:active,
  .skip:active,
  .plain:active,
  .gold:active {
    scale: 0.96;
  }
  .skip:disabled {
    opacity: 0.4;
    cursor: default;
  }
  ol {
    flex: 1;
    display: flex;
    gap: 0.25rem;
  }
  li {
    flex: 1;
  }
  /* Thin to look at, tall enough for a finger. */
  li button {
    display: flex;
    align-items: center;
    width: 100%;
    height: 2.75rem;
    cursor: pointer;
  }
  li button::before {
    content: '';
    width: 100%;
    height: 0.25rem;
    border-radius: 1rem;
    background: #ffffff59;
    transition: background-color 150ms ease-out;
  }
  li button:hover::before {
    background: #ffffff99;
  }
  li button {
    position: relative;
  }
  i {
    position: absolute;
    inset: calc(50% - 0.125rem) 0;
    height: 0.25rem;
    border-radius: 1rem;
    background: var(--color-lamp);
    transform-origin: left;
  }
  .slow {
    animation: wait 900ms ease-in-out infinite alternate;
  }
  @keyframes wait {
    to {
      opacity: 0.45;
    }
  }
  a:focus-visible,
  button:focus-visible {
    outline-color: #fff;
  }
  /* Phones held sideways. */
  @media (max-height: 540px) {
    .film {
      gap: 0.4rem;
    }
    h1 {
      font-size: 2rem;
    }
    .words p {
      margin-top: 0.25rem;
      font-size: 1rem;
    }
    .words .ways {
      margin-top: 0.5rem;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    * {
      transition: none !important;
      animation: none !important;
    }
  }
</style>
