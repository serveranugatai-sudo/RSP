<script lang="ts">
  import { onMount } from 'svelte';
  import { fade } from 'svelte/transition';
  import { HOURS, toneAt, type Hour } from '../lib/day';
  import { distance, groundUrl, headingTo, stopOf, stops, TIMES, timeNow, waysFrom, type Spot } from '../lib/ground';
  import { createRooms, type Rooms, type View } from '../lib/rooms';
  import project from '../lib/project.json';
  import flat from '../lib/flat-1105.json';
  import GroundMap from './GroundMap.svelte';

  /** Where the walk ends: the lifts go up to the flat you can step into. */
  const LIFTS = stops[stops.length - 1].id;
  const UP: Spot = [18.2, 5];
  const flatPath = `/flat/${flat.id}/`;

  /** Where you stand; the address says the same, so Back works. */
  let current = $state(stops[0].id);
  let hour = $state<Hour>('forenoon');
  let opening = $state<string | null>(null);
  let missing = $state<string | null>(null);
  let ready = $state(false);
  let moved = $state(false);
  let listed = $state(false);
  let view = $state.raw<View>({ heading: 0, pitch: 0, reach: 0.7, aspect: 1 });
  let stageWidth = $state(0);
  let stageHeight = $state(0);
  let canvas: HTMLCanvasElement;
  let walk: Rooms | undefined;

  const stop = $derived(stopOf(current)!);
  const place = $derived(stops.indexOf(stop));
  const next = $derived(stops[place + 1]);
  const picture = (id: string) => `${hour}/${id}`;
  const path = (id: string) => (id === stops[0].id ? '/tour/' : `/tour/#${id}`);
  const readUrl = () => stopOf(location.hash.slice(1))?.id ?? stops[0].id;

  /** Arrows on the ground towards the stops you can walk to. */
  const arrows = $derived.by(() => {
    const ways = waysFrom(current).map((to) => ({ to, name: stopOf(to)!.name, turn: headingTo(stop.at, stopOf(to)!.at), away: Math.min(distance(stop.at, stopOf(to)!.at), 6), up: -1 }));
    if (current === LIFTS) ways.push({ to: '', name: `Up to Flat ${flat.id}`, turn: headingTo(stop.at, UP), away: distance(stop.at, UP), up: -0.2 });
    return ways.flatMap(({ to, name, turn, away, up }) => {
      // The spot in the camera's own directions: right, up and forward.
      const [x, z] = [Math.sin(turn - view.heading) * away, Math.cos(turn - view.heading) * away];
      const [c, s] = [Math.cos(view.pitch), Math.sin(view.pitch)];
      const [high, ahead] = [up * c - z * s, z * c + up * s];
      const half = 24 + name.length * 4;
      const left = stageWidth * (0.5 + x / ahead / view.reach / view.aspect / 2);
      const top = stageHeight * (0.5 - high / ahead / view.reach / 2);
      const seen = ahead > 0.2 && left > 10 && left < stageWidth - 10;
      if (seen && top > 60 && top < stageHeight - 30) return [{ to, name, point: 0, left: Math.min(Math.max(left, half + 6), stageWidth - half - 6), top }];
      // The way on waits at the edge of the picture while you look elsewhere.
      if (seen || to !== next?.id) return [];
      return [{ to, name, point: x < 0 ? -90 : 90, left: x < 0 ? half + 12 : stageWidth - half - 12, top: stageHeight * 0.55 }];
    });
  });

  async function arrive(to: string) {
    missing = null;
    if (ready && to === current) return void (opening = null);
    const [from, goal] = [stop, stopOf(to)!];
    opening = to;
    const near = ready && waysFrom(from.id).includes(to);
    const ok = await walk!.enter(picture(to), headingTo(goal.at, goal.look), near ? headingTo(from.at, goal.at) : undefined);
    if (opening !== to) return; // Someone chose another place meanwhile.
    opening = null;
    if (!ok) return void (missing = goal.name);
    current = to;
    if (!ready) walk!.show(true);
    ready = true;
    if (near) walk!.face(headingTo(goal.at, goal.look));
    walk!.prepare(waysFrom(to).map(picture));
  }

  function go(to: string) {
    if (!to) return void (location.href = flatPath);
    if (to === (opening ?? current)) return;
    history.pushState(null, '', path(to));
    void arrive(to);
  }

  function follow(event: MouseEvent, to: string) {
    if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    listed = false;
    go(to);
  }

  /** The same spot at another time of day, facing the same way. */
  async function light(to: Hour) {
    if (to === hour || !ready) return;
    const before = hour;
    hour = to;
    missing = null;
    const at = opening ?? current;
    const ok = await walk!.swap(picture(at));
    if (hour !== to) return;
    if (!ok && at === (opening ?? current)) {
      hour = before;
      missing = 'That time of day';
    } else if (ok) walk!.prepare(waysFrom(current).map(picture));
  }

  function turn(way: 1 | -1) {
    moved = true;
    walk?.turnBy((way * Math.PI) / 4);
  }

  function keys(event: KeyboardEvent) {
    if (event.altKey || event.ctrlKey || event.metaKey || (event.target as HTMLElement).closest?.('fieldset')) return;
    if (event.key === 'ArrowLeft') turn(-1);
    else if (event.key === 'ArrowRight') turn(1);
    else if (event.key === 'ArrowUp' && next && !(event.target as HTMLElement).closest?.('nav')) go(next.id);
    else if (event.key === 'Escape') listed = false;
  }

  onMount(() => {
    hour = timeNow();
    try {
      walk = createRooms({
        canvas,
        url: groundUrl,
        small: matchMedia('(max-width: 480px)').matches,
        reducedMotion: matchMedia('(prefers-reduced-motion: reduce)').matches,
        onMove: (now) => (view = now),
      });
    } catch (error) {
      console.error('Walk unavailable', error);
      missing = 'This walk';
      return;
    }
    void arrive(readUrl());
    const back = () => void arrive(readUrl());
    addEventListener('popstate', back);
    return () => {
      removeEventListener('popstate', back);
      walk?.destroy();
    };
  });
</script>

<svelte:window onkeydown={keys} />

<main class="page">
  <header>
    <a href="/">{project.name}</a>
    <p>{project.location}</p>
  </header>

  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div class="stage" onpointerdown={() => ((moved = true), (listed = false))} bind:clientWidth={stageWidth} bind:clientHeight={stageHeight}>
    <canvas bind:this={canvas} class:ready style:filter={toneAt(HOURS.indexOf(hour))} aria-hidden="true"></canvas>

    <!-- The same places are links in the menu, for keyboards and screen readers. -->
    {#if ready}
      {#each arrows as { to, name, point, left, top } (to)}
        <button type="button" class="name door" class:up={!to} class:busy={opening === to} tabindex="-1" aria-hidden="true" style:transform="translate({left}px, {top}px) translate(-50%, -50%)" onclick={() => go(to)}>
          <svg viewBox="0 0 24 24" style:rotate="{point}deg"><path d="M12 19V5M6 11l6-6 6 6" /></svg>{name}
        </button>
      {/each}
      <div class="turns">
        {#if !moved}<p class="hint" out:fade={{ duration: 200 }}>Drag to look round</p>{/if}
        <button type="button" class="turn" aria-label="Turn left" onclick={() => turn(-1)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg></button>
        <button type="button" class="turn" aria-label="Turn right" onclick={() => turn(1)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" /></svg></button>
      </div>
      <div class="map"><GroundMap {current} heading={view.heading} onpick={go} /></div>
    {/if}
    <p class="note">Artist's impression</p>
  </div>

  <!-- Over the picture on a wide screen, under it on a phone, as in FloorPicker. -->
  <div class="menus">
    <section class="title" aria-label="Where you are">
      <a href="/" class="back"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg>All blocks</a>
      <h1>{stop.name}</h1>
      <p class="about" aria-live="polite">
        {#if missing}{missing} could not be loaded. Check your connection, then try again.
        {:else}{stop.about}{/if}
      </p>
    </section>
    <div class="keys">
      <button type="button" class="key list" aria-expanded={listed} aria-controls="stops" onclick={() => (listed = !listed)}>Places<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg></button>
    </div>
    <a class="on" href={next ? path(next.id) : flatPath} onclick={(e) => next && follow(e, next.id)}>
      <span>{next ? `Next: ${next.name}` : `Up to Flat ${flat.id}`}</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" /></svg>
    </a>
    <fieldset class="times">
      <legend>Time of day</legend>
      {#each TIMES as { hour: at, name } (at)}
        <label><input type="radio" name="time" value={at} checked={hour === at} onchange={() => void light(at)} /><span>{name}</span></label>
      {/each}
    </fieldset>
    <nav id="stops" class:listed aria-label="Places on the walk">
      {#each stops as { id, name }, i (id)}
        <a href={path(id)} class:busy={opening === id} aria-current={current === id ? 'true' : undefined} onclick={(e) => follow(e, id)}><span>{name}</span><small>{i + 1}</small></a>
      {/each}
    </nav>
  </div>
</main>

<style>
  /* The picture fills the screen, laid out like FloorPicker. */
  .page {
    position: relative;
    display: grid;
    grid-template-rows: minmax(0, 1fr) auto;
    height: 100dvh;
    min-height: 30rem;
    overflow: hidden;
    background: var(--bg);
  }
  header {
    position: absolute;
    z-index: 2;
    top: calc(0.9rem + env(safe-area-inset-top));
    left: calc(1.1rem + env(safe-area-inset-left));
    max-width: calc(100% - 9.5rem);
    pointer-events: none;
  }
  header a {
    pointer-events: auto;
    font-family: var(--font-sign);
    font-size: 1.5rem;
    line-height: 1;
    text-wrap: balance;
  }
  header p {
    margin-top: 0.3rem;
    font-size: clamp(0.75rem, 3.55vw, 0.875rem);
    line-height: 1.3;
    white-space: nowrap;
  }
  .stage {
    position: relative;
    overflow: hidden;
    background: #1b1713;
  }
  /* Keeps the words readable on a bright wall. */
  .stage::after {
    content: '';
    position: absolute;
    inset: 0 0 auto;
    height: 8rem;
    background: linear-gradient(#0f0c0a99, #0f0c0a00);
    pointer-events: none;
  }
  .note,
  header {
    color: #fff;
    text-shadow: 0 1px 10px #000a;
  }
  header a:focus-visible {
    outline-color: #fff;
  }
  .menus {
    position: relative;
    z-index: 2;
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    gap: 0.7rem 1rem;
    padding: 0.5rem 0.9rem calc(0.8rem + env(safe-area-inset-bottom));
    background: var(--bg);
  }
  canvas {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
  }
  canvas {
    visibility: hidden;
    cursor: grab;
    touch-action: none;
  }
  canvas.ready {
    visibility: visible;
  }
  canvas:active {
    cursor: grabbing;
  }
  .name {
    position: absolute;
    top: 0;
    left: 0;
    display: flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.25rem 0.65rem;
    border-radius: 0.5rem;
    background: #f8f8f6e6;
    box-shadow: 0 2px 10px #231d1726;
    font-size: 0.9375rem;
    font-weight: 500;
    white-space: nowrap;
    cursor: pointer;
    transition: background-color 150ms ease-out;
  }
  /* A finger needs more than the label's own height. */
  .name::before {
    content: '';
    position: absolute;
    inset: -0.5rem -0.15rem;
  }
  .name:hover {
    background: var(--color-lamp);
    color: var(--on-lamp);
  }
  .door {
    padding: 0.4rem 0.8rem 0.4rem 0.6rem;
    border-radius: 2rem;
  }
  svg {
    width: 1.25rem;
    fill: none;
    stroke: currentColor;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .door svg {
    width: 1.1rem;
  }
  .busy {
    animation: wait 900ms ease-in-out infinite alternate;
  }
  @keyframes wait {
    to {
      opacity: 0.45;
    }
  }
  .turns {
    position: absolute;
    z-index: 1;
    right: calc(0.75rem + env(safe-area-inset-right));
    bottom: 0.75rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
    pointer-events: none;
  }
  .turn {
    display: grid;
    place-items: center;
    width: 2.75rem;
    height: 2.75rem;
    border-radius: 50%;
    background: var(--glass);
    -webkit-backdrop-filter: var(--frost);
    backdrop-filter: var(--frost);
    box-shadow: var(--rim);
    cursor: pointer;
    pointer-events: auto;
  }
  .turn:hover {
    background: var(--glass-hot);
  }
  .turn:active {
    scale: 0.94;
  }
  .hint {
    padding: 0.35rem 0.9rem;
    border-radius: 2rem;
    background: #0f0c0ac7;
    color: #fff;
    white-space: nowrap;
  }
  .map {
    position: absolute;
    z-index: 1;
    top: calc(0.75rem + env(safe-area-inset-top));
    right: calc(0.75rem + env(safe-area-inset-right));
    width: 7rem;
    padding: 0.45rem;
    border-radius: 0.9rem;
    background: var(--glass);
    -webkit-backdrop-filter: var(--frost);
    backdrop-filter: var(--frost);
    box-shadow: var(--rim);
  }
  .note {
    position: absolute;
    z-index: 1;
    top: calc(4rem + env(safe-area-inset-top));
    left: calc(1.1rem + env(safe-area-inset-left));
    max-width: 13.5rem;
    font-size: 0.8125rem;
    line-height: 1.25;
    pointer-events: none;
  }

  .back {
    display: inline-flex;
    align-items: center;
    gap: 0.2rem;
    min-height: 2.25rem;
    margin-left: -0.35rem;
    padding-right: 0.5rem;
  }
  .back:hover {
    text-decoration: underline;
    text-underline-offset: 0.2em;
  }
  h1 {
    font-family: var(--font-sign);
    font-size: 1.875rem;
    line-height: 1;
  }
  .about {
    margin-top: 0.25rem;
    font-size: 0.9375rem;
    line-height: 1.35;
    text-wrap: balance;
  }
  .key {
    display: flex;
    align-items: center;
    gap: 0.35rem;
    min-height: 2.75rem;
    padding: 0 1rem;
    border-radius: 0.6rem;
    background: var(--raised);
    font-weight: 500;
    white-space: nowrap;
    cursor: pointer;
  }
  .key:hover {
    background: var(--line);
  }
  /* On a phone the rooms are a strip to swipe. */
  .list,
  nav small {
    display: none;
  }
  nav {
    grid-column: 1 / -1;
    display: flex;
    gap: 0.4rem;
    margin-inline: -0.9rem;
    padding-inline: 0.9rem;
    overflow-x: auto;
    scrollbar-width: none;
  }
  nav a {
    flex: none;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    min-height: 2.75rem;
    padding: 0.2rem 0.9rem;
    border-radius: 0.5rem;
    background: var(--raised);
    font-weight: 500;
    transition: background-color 150ms ease-out;
  }
  nav a:hover {
    background: var(--line);
  }
  nav a[aria-current] {
    background: var(--gold);
    color: var(--on-lamp);
  }
  nav a:focus-visible {
    outline-offset: -3px;
  }
  small {
    font-size: 0.9375rem;
    font-weight: 400;
    color: var(--quiet);
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }
  a[aria-current] small {
    color: inherit;
  }

  /* The way on, and the time of day. */
  .on {
    grid-column: 1 / -1;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.5rem;
    min-height: 2.75rem;
    padding: 0 1rem;
    border-radius: 0.6rem;
    background: var(--gold);
    color: var(--on-lamp);
    font-weight: 500;
    white-space: nowrap;
  }
  .on:hover {
    filter: brightness(1.06);
  }
  .on:active {
    scale: 0.98;
  }
  .name.up {
    background: var(--gold);
    color: var(--on-lamp);
  }
  .name.door:not(.up) {
    color: #231d17;
  }
  .times {
    grid-column: 1 / -1;
    display: flex;
    gap: 0.25rem;
    margin: 0;
    padding: 0.25rem;
    border: 0;
    border-radius: 0.8rem;
    background: var(--raised);
  }
  legend {
    float: left;
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
  .times label {
    position: relative;
    flex: 1;
    display: grid;
    place-items: center;
    min-height: 2.75rem;
    padding: 0 0.7rem;
    border-radius: 0.6rem;
    font-weight: 500;
    cursor: pointer;
  }
  .times label:hover {
    background: var(--glass-hot);
  }
  .times label:has(:checked) {
    background: var(--gold);
    color: var(--on-lamp);
  }
  .times label:has(:focus-visible) {
    outline: 2px solid var(--ink);
    outline-offset: 2px;
  }
  .times input {
    position: absolute;
    inset: 0;
    opacity: 0;
    cursor: pointer;
  }

  /* Wide screens, and phones held sideways: menus float in the corners. */
  @media (min-width: 1024px), (min-width: 640px) and (max-height: 540px) {
    .page {
      --edge: clamp(0.75rem, 2.4dvh, 1.5rem);
      display: block;
      min-height: 20rem;
    }
    .stage {
      height: 100%;
    }
    .stage::after {
      inset: 0;
      height: auto;
      background: radial-gradient(46rem 24rem at 0 0, #0f0c0ab3, #0f0c0a00);
    }
    header {
      top: var(--edge);
      left: calc(var(--edge) + env(safe-area-inset-left));
      max-width: none;
    }
    .menus {
      display: contents;
    }
    .title,
    .keys,
    nav {
      position: absolute;
      z-index: 2;
    }
    .on,
    .times {
      position: absolute;
      z-index: 2;
      bottom: var(--edge);
    }
    .on {
      left: 50%;
      min-height: 3rem;
      padding-inline: 1.4rem;
      border-radius: 0.95rem;
      box-shadow: 0 10px 30px #0605044d;
      font-size: 1.0625rem;
      translate: -50% calc(-3.9rem);
    }
    .times {
      left: 50%;
      background: var(--glass);
      -webkit-backdrop-filter: var(--frost);
      backdrop-filter: var(--frost);
      box-shadow: var(--rim);
      border-radius: 1rem;
      translate: -50% 0;
    }
    .times label {
      min-width: 4.75rem;
      min-height: 2.5rem;
    }
    .title {
      top: calc(var(--edge) + 3.6rem);
      left: calc(var(--edge) + env(safe-area-inset-left));
      width: 17rem;
      pointer-events: none;
    }
    .back {
      pointer-events: auto;
    }
    .title {
      color: #fff;
      text-shadow: 0 1px 10px #0009;
    }
    .back:focus-visible {
      outline-color: #fff;
    }
    h1 {
      font-size: 3.25rem;
    }
    .about {
      margin-top: 0.5rem;
      font-size: 1rem;
      line-height: 1.4;
    }
    .keys {
      top: var(--edge);
      right: calc(var(--edge) + env(safe-area-inset-right));
      display: flex;
      gap: 0.5rem;
    }
    .key,
    nav {
      background: var(--glass);
      -webkit-backdrop-filter: var(--frost);
      backdrop-filter: var(--frost);
      box-shadow: var(--rim);
    }
    .key {
      border-radius: 0.85rem;
    }
    .key:hover {
      background: var(--glass-hot);
    }
    nav small {
      color: var(--mist);
    }
    .list {
      display: flex;
    }
    .list svg {
      margin-right: -0.3rem;
      transition: rotate 150ms ease-out;
    }
    .list[aria-expanded='true'] svg {
      rotate: 180deg;
    }
    nav {
      top: calc(var(--edge) + 3.25rem);
      right: calc(var(--edge) + env(safe-area-inset-right));
      display: none;
      width: 18rem;
      max-height: calc(100% - var(--edge) * 2 - 7rem);
      margin: 0;
      padding: 0.35rem;
      border-radius: 1rem;
      overflow-y: auto;
      scrollbar-width: thin;
    }
    nav.listed {
      display: block;
    }
    nav a {
      min-height: clamp(2.25rem, (100dvh - 12rem) / 12, 2.75rem);
      padding-inline: 0.7rem;
      background: none;
    }
    nav a:hover {
      background: var(--glass-hot);
    }
    nav a[aria-current] {
      background: var(--gold);
    }
    nav small {
      display: inline;
    }
    .map {
      top: auto;
      right: auto;
      bottom: var(--edge);
      left: calc(var(--edge) + env(safe-area-inset-left));
      width: 10.5rem;
    }
    .turns {
      right: calc(var(--edge) + env(safe-area-inset-right));
      bottom: calc(var(--edge) + 0.9rem);
    }
    .note {
      top: auto;
      right: calc(var(--edge) + env(safe-area-inset-right));
      bottom: var(--edge);
      left: auto;
      max-width: none;
      line-height: 1;
    }
  }
  /* Phones held sideways. */
  @media (min-width: 640px) and (max-height: 540px) {
    header p,
    .about {
      display: none;
    }
    .title {
      top: calc(var(--edge) + 1.9rem);
    }
    .on {
      translate: -62% calc(-3.6rem);
    }
    .times {
      translate: -62% 0;
    }
    h1 {
      font-size: 1.75rem;
    }
    .map {
      width: 7rem;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    * {
      transition: none !important;
      animation: none !important;
    }
  }
</style>
