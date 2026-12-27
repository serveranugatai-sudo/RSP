<script lang="ts">
  import { onMount } from 'svelte';
  import { fade } from 'svelte/transition';
  import { distance, doorsOf, flat, headingTo, middleOf, onPicture, roomOf, rooms } from '../lib/flat';
  import { createOrbit, turnUrl, type Orbit } from '../lib/orbit';
  import { createRooms, type Rooms, type View } from '../lib/rooms';
  import project from '../lib/project.json';
  import FlatMap from './FlatMap.svelte';

  const SMALL_SCREEN = '(max-width: 480px)';
  const floorPath = `/floor/${flat.floor}/`;
  const bathroom = (id: string) => id.startsWith('bath');

  /** The room you stand in, or null for the whole flat. The address says the same, so Back works. */
  let room = $state<string | null>(null);
  /** The room whose picture is on its way, and the one that would not come. */
  let opening = $state<string | null>(null);
  let missing = $state<string | null>(null);
  let turnState = $state<'loading' | 'ready' | 'failed'>('loading');
  let small = $state(false);
  let moved = $state(false);
  /** Whether the list of rooms is open; on a phone it always shows. */
  let listed = $state(false);
  let frame = $state(0);
  let box = $state.raw({ left: 0, top: 0, width: 0, height: 0 });
  let view = $state.raw<View>({ heading: 0, pitch: 0, reach: 0.7, aspect: 1 });
  let stageWidth = $state(0);
  let stageHeight = $state(0);
  let whole: HTMLCanvasElement;
  let inside: HTMLCanvasElement;
  let orbit: Orbit | undefined;
  let walk: Rooms | undefined;
  let reducedMotion = false;

  const standing = $derived(roomOf(room));

  /** Room names over the whole flat, nearest last so they lie on top. */
  const names = $derived(
    room || turnState !== 'ready'
      ? []
      : rooms
          .filter((r) => !bathroom(r.id))
          .map((r) => ({ id: r.id, name: stageWidth < 700 ? r.short : r.name, spot: onPicture(frame, middleOf(r), 1.1) }))
          .sort((a, b) => a.spot[1] - b.spot[1])
          .map(({ id, name, spot }) => ({ id, name, x: box.left + spot[0] * box.width, y: box.top + spot[1] * box.height })),
  );

  /** The doors you can see from where you stand. */
  const doors = $derived.by(() => {
    if (!standing) return [];
    const found = doorsOf(standing.id).flatMap(({ to, at }) => {
      const away = distance(standing.at, at);
      const turn = headingTo(standing.at, at) - view.heading;
      // The door in the camera's own directions: right, up and forward.
      const [x, y, z] = [Math.sin(turn) * away, 1.25 - flat.eye, Math.cos(turn) * away];
      const [c, s] = [Math.cos(view.pitch), Math.sin(view.pitch)];
      const [up, ahead] = [y * c - z * s, z * c + y * s];
      if (ahead < 0.2) return [];
      const left = stageWidth * (0.5 + x / ahead / view.reach / view.aspect / 2);
      const top = stageHeight * (0.5 - up / ahead / view.reach / 2);
      if (left < 10 || left > stageWidth - 10 || top < 60 || top > stageHeight - 40) return [];
      const name = roomOf(to)!.name;
      const half = 24 + name.length * 4;
      return [{ to, name, half, left: Math.min(Math.max(left, half + 6), stageWidth - half - 6), top }];
    });
    // Doors behind one another would share a spot, so the later label moves up.
    found.forEach((door, i) => {
      while (found.slice(0, i).some((other) => Math.abs(other.left - door.left) < other.half + door.half && Math.abs(other.top - door.top) < 40)) door.top -= 42;
    });
    return found;
  });

  const readUrl = () => roomOf(location.hash.slice(1))?.id ?? null;
  const path = (id: string | null) => `/flat/${flat.id}/${id ? `#${id}` : ''}`;

  function startRooms() {
    if (walk) return true;
    try {
      walk = createRooms({ canvas: inside, small, reducedMotion, onMove: (now) => (view = now) });
      return true;
    } catch (error) {
      console.error('Rooms unavailable', error);
      return false;
    }
  }

  async function arrive(to: string | null) {
    const from = roomOf(room);
    const next = roomOf(to);
    missing = null;
    if (!next) {
      opening = null;
      room = null;
      walk?.show(false);
      orbit?.show(true);
      return;
    }
    if (to === room) return;
    opening = next.id;
    const facing = headingTo(next.at, next.look);
    const door = from && doorsOf(from.id).find((way) => way.to === next.id);
    const entered = startRooms() && (await walk!.enter(next.id, facing, door ? headingTo(from.at, door.at) : undefined, (-(next.down ?? 0) * Math.PI) / 180));
    if (opening !== next.id) return; // Someone chose another room meanwhile.
    opening = null;
    if (!entered) {
      missing = next.id;
      return;
    }
    room = next.id;
    orbit?.show(false);
    walk!.show(true);
    walk!.prepare(doorsOf(next.id).map((way) => way.to));
  }

  function go(to: string | null) {
    if (to === (opening ?? room)) return;
    history.pushState(null, '', path(to));
    void arrive(to);
  }

  function follow(event: MouseEvent, to: string | null) {
    if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    listed = false;
    go(to);
  }

  function turn(way: 1 | -1) {
    moved = true;
    if (room) walk?.turnBy((way * Math.PI) / 4);
    else orbit?.turnBy(way / 12);
  }

  function keys(event: KeyboardEvent) {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === 'ArrowLeft') turn(-1);
    else if (event.key === 'ArrowRight') turn(1);
    else if (event.key === 'Escape' && listed) listed = false;
    else if (event.key === 'Escape' && room) go(null);
  }

  onMount(() => {
    small = matchMedia(SMALL_SCREEN).matches;
    reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
    try {
      orbit = createOrbit({
        canvas: whole,
        small,
        reducedMotion,
        onMove: (at, place) => {
          frame = at;
          box = place;
        },
        onReady: () => (turnState = 'ready'),
        onError: () => (turnState = 'failed'),
      });
    } catch (error) {
      console.error('Turning view unavailable', error);
      turnState = 'failed';
    }
    const first = readUrl();
    if (!first) orbit?.show(true);
    else void arrive(first).then(() => room || orbit?.show(true));
    const back = () => void arrive(readUrl());
    addEventListener('popstate', back);
    return () => {
      removeEventListener('popstate', back);
      orbit?.destroy();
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
  <div class="stage" class:indoors={room} onpointerdown={() => ((moved = true), (listed = false))} bind:clientWidth={stageWidth} bind:clientHeight={stageHeight}>
    {#if turnState !== 'ready' && !room}
      <img class="still" src={turnUrl(false, 0)} alt="Flat {flat.id} from above, with the ceiling off" width={flat.turn.width} height={flat.turn.height} />
    {/if}
    <canvas bind:this={whole} class:ready={turnState === 'ready' && !room} aria-hidden="true"></canvas>
    <canvas bind:this={inside} class="inside" class:ready={room} aria-hidden="true"></canvas>

    <!-- The same rooms are links in the menu, for keyboards and screen readers. -->
    {#each names as { id, name, x, y } (id)}
      <button type="button" class="name" class:busy={opening === id} tabindex="-1" aria-hidden="true" style:transform="translate({x}px, {y}px) translate(-50%, -50%)" onclick={() => go(id)}>{name}</button>
    {/each}
    {#each doors as { to, name, left, top } (to)}
      <button type="button" class="name door" class:busy={opening === to} tabindex="-1" aria-hidden="true" style:transform="translate({left}px, {top}px) translate(-50%, -50%)" onclick={() => go(to)}>
        <svg viewBox="0 0 24 24"><path d="M12 19V5M6 11l6-6 6 6" /></svg>{name}
      </button>
    {/each}

    {#if room || turnState === 'ready'}
      <div class="turns">
        {#if !moved}<p class="hint" out:fade={{ duration: 200 }}>{room ? 'Drag to look round' : 'Drag to turn, tap a room'}</p>{/if}
        <button type="button" class="turn" aria-label="Turn left" onclick={() => turn(-1)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg></button>
        <button type="button" class="turn" aria-label="Turn right" onclick={() => turn(1)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" /></svg></button>
      </div>
    {/if}
    {#if room}
      <div class="map"><FlatMap current={room} heading={view.heading} onpick={go} /></div>
    {/if}
    <p class="note">Artist's impression. Furniture, colours and finishes are ideas.</p>
  </div>

  <!-- Over the picture on a wide screen, under it on a phone, as in FloorPicker. -->
  <div class="menus" class:indoors={room}>
    <section class="title" aria-label="Flat {flat.id}">
      <a href={floorPath} class="back"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg>Floor {flat.floor}</a>
      <h1>{standing ? standing.name : `Flat ${flat.id}`}</h1>
      <p class="about" aria-live="polite">
        {#if missing}{roomOf(missing)?.name} could not be loaded. Check your connection, then press it again.
        {:else if standing}{standing.size}, in Flat {flat.id}
        {:else}{flat.type}, {flat.area.built.toLocaleString('en-IN')} sq ft built-up, {flat.area.super.toLocaleString('en-IN')} super built-up{/if}
      </p>
    </section>
    <div class="keys">
      {#if room}<button type="button" class="key out" onclick={() => go(null)}>Whole flat</button>{/if}
      <button type="button" class="key list" aria-expanded={listed} aria-controls="rooms" onclick={() => (listed = !listed)}>Rooms<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg></button>
    </div>
    <nav id="rooms" class:listed aria-label="Rooms">
      {#each rooms as { id, name, size } (id)}
        <a href={path(id)} class:busy={opening === id} aria-current={room === id ? 'true' : undefined} onclick={(e) => follow(e, id)}><span>{name}</span><small>{size}</small></a>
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
    background: radial-gradient(circle at 50% 45%, #f1eee7, #d9d8d2);
  }
  .stage.indoors {
    background: #cfc9bd;
  }
  /* Keeps the words readable on a bright wall. */
  .stage.indoors::after {
    content: '';
    position: absolute;
    inset: 0 0 auto;
    height: 8rem;
    background: linear-gradient(#0f0c0a99, #0f0c0a00);
    pointer-events: none;
  }
  .indoors .note,
  .page:has(.stage.indoors) header {
    color: #fff;
    text-shadow: 0 1px 10px #000a;
  }
  .page:has(.stage.indoors) header a:focus-visible {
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
  canvas,
  .still {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
  }
  .still {
    object-fit: contain;
  }
  canvas {
    visibility: hidden;
    cursor: grab;
    touch-action: pan-y;
  }
  canvas.inside {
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
  @media (max-width: 700px) {
    .name:not(.door) {
      padding: 0.15rem 0.45rem;
      font-size: 0.8125rem;
    }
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
    .stage.indoors::after {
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
    .title {
      top: calc(var(--edge) + 3.6rem);
      left: calc(var(--edge) + env(safe-area-inset-left));
      width: 17rem;
      pointer-events: none;
    }
    .back {
      pointer-events: auto;
    }
    .indoors .title {
      color: #fff;
      text-shadow: 0 1px 10px #0009;
    }
    .indoors .back:focus-visible {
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
      top: calc(var(--edge) + 1.6rem);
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
