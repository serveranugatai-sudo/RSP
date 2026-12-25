<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { fade } from 'svelte/transition';
  import project from '../lib/project.json';
  import { skyCamera } from '../lib/camera';
  import { outlinesFrom, placeAt } from '../lib/sky';
  import { createTurn, floorAt, imageUrl, pictureUrl, type Look, type Turn } from '../lib/turn';

  let { initialPlace = null, initialFloor = null }: { initialPlace?: string | null; initialFloor?: number | null } = $props();

  /** Phones get lighter, squarer images. */
  const SMALL_SCREEN = '(max-width: 480px)';
  const LOOKS: { id: Look; name: string }[] = [
    { id: 'day', name: 'Day' },
    { id: 'sunset', name: 'Sunset' },
    { id: 'night', name: 'Night' },
  ];
  /** Times of day whose pictures are finished; the others cannot be chosen yet. */
  const FINISHED: Look[] = ['day', 'sunset', 'night'];
  /** The block with clickable floors and a view from every side. */
  const TOWER = 'F';

  const total = project.tower.floors;
  const floors = Array.from({ length: total }, (_, i) => total - i);
  const nameOf = (id: string) => project.places.find((place) => place.id === id)?.name ?? '';

  // svelte-ignore state_referenced_locally
  let place = $state<string | null>(initialPlace);
  // svelte-ignore state_referenced_locally
  let selected = $state<number | null>(initialFloor);
  let hovered = $state<number | null>(null);
  let pointed = $state<string | null>(null);
  let look = $state<Look>('sunset');
  /** The time of day asked for; `look` follows once its picture has loaded. */
  let wanted = $state<Look>('sunset');
  /** What the stage shows; it trails `place` while the camera is flying. */
  // svelte-ignore state_referenced_locally
  let shown = $state<string | null>(initialPlace);
  let flying = $state(false);
  let small = $state(false);
  let status = $state<'loading' | 'ready' | 'failed'>('loading');
  let mounted = $state(false);
  let stageWidth = $state(0);
  let stageHeight = $state(0);
  let canvas: HTMLCanvasElement;
  let skyCanvas: HTMLCanvasElement;
  let film: HTMLVideoElement;
  let label: HTMLElement;
  let turn = $state.raw<Turn>();
  let sky = $state.raw<Turn>();
  let skyStatus = $state<'loading' | 'ready' | 'failed'>('loading');
  let outlines = $state.raw(outlinesFrom(skyCamera(0)));
  let reducedMotion = false;
  let journey = 0;
  let layer = 0;
  const raise = () => ++layer;

  const marked = $derived(hovered ?? selected);
  const floorPath = (floor: number) => `/floor/${floor}/`;
  const placePath = (id: string | null) => (id ? `/block/${id.toLowerCase()}/` : '/');
  const still = (id: string | null, isSmall: boolean, time: Look = look) =>
    id === TOWER ? imageUrl(time, 0, isSmall) : pictureUrl(time, isSmall, `${id ?? 'sky'}.webp`);
  /** The view on the stage, if it can be turned. */
  const turning = $derived(
    shown === TOWER && status === 'ready' ? turn : shown === null && skyStatus === 'ready' ? sky : undefined,
  );
  const heading = $derived(selected ? `Floor ${selected}` : place ? nameOf(place) : 'Choose your block');

  /** Block names on the sky picture, kept inside the visible part of it. */
  const tags = $derived.by(() => {
    if (!stageWidth) return [];
    const width = small ? 1000 : 1600;
    const scale = Math.max(stageWidth / width, stageHeight / 1000);
    return outlines.map(({ id, tag }) => ({
      id,
      x: Math.min(Math.max((tag[0] - 800) * scale + stageWidth / 2, 34), stageWidth - 48),
      y: (tag[1] - 500) * scale + stageHeight / 2,
    }));
  });

  function readUrl(): [string | null, number | null] {
    const floor = location.pathname.match(/^\/floor\/(\d+)\/?$/);
    if (floor) return [TOWER, Number(floor[1])];
    const id = location.pathname.match(/^\/block\/(\w+)\/?$/)?.[1];
    return [project.places.find((p) => p.id.toLowerCase() === id)?.id ?? null, null];
  }

  function setTitle() {
    document.title = place ? `${heading}, ${project.name}` : `${project.name}, Ranchi`;
  }

  /** Loads a picture before it is needed; false if it cannot be shown. */
  function ready(url: string) {
    const image = new Image();
    image.src = url;
    return image.decode().then(
      () => true,
      () => false,
    );
  }

  function startTurn() {
    if (turn || status === 'failed') return;
    try {
      turn = createTurn({
        scene: 'tower',
        look,
        canvas,
        small,
        reducedMotion,
        pick: (camera, x, y) => floorAt(camera, x, y, total),
        onHover: (floor) => (hovered = floor),
        onSelect: (floor) => go(TOWER, floor),
        onLabel: (x, y) => {
          const limit = canvas.clientWidth - label.offsetWidth - 8;
          label.style.transform = `translate(${Math.min(x + 10, limit)}px, ${y}px) translateY(-50%)`;
        },
        onReady: () => (status = 'ready'),
        onError: () => (status = 'failed'),
      });
    } catch (error) {
      console.error('Turning view unavailable', error);
      status = 'failed';
    }
  }

  function startSky() {
    if (sky || skyStatus === 'failed') return;
    try {
      sky = createTurn({
        scene: 'sky',
        look,
        canvas: skyCanvas,
        small,
        reducedMotion,
        pick: placeAt,
        onHover: (id) => {
          pointed = id;
          if (id) prepare(id);
        },
        onSelect: (id) => go(id),
        onMove: (camera) => (outlines = outlinesFrom(camera)),
        onReady: () => (skyStatus = 'ready'),
        onError: () => {
          skyStatus = 'failed';
          outlines = outlinesFrom(skyCamera(0));
        },
      });
    } catch (error) {
      console.error('Turning view unavailable', error);
      skyStatus = 'failed';
    }
  }

  const filmUrl = (id: string, back: boolean) => pictureUrl(look, small, `fly-${id}${back ? '-back' : ''}.mp4`);

  /** Plays a flight; resolves early if it cannot start soon, so nobody is left waiting. */
  function play(url: string, current: () => boolean) {
    return new Promise<void>((resolve) => {
      const events = new AbortController();
      const finish = () => {
        clearTimeout(patience);
        events.abort();
        resolve();
      };
      let patience = setTimeout(finish, 2500);
      const on = (type: string, handler: () => void) => film.addEventListener(type, handler, { signal: events.signal });
      on('playing', () => {
        if (!current()) return finish();
        clearTimeout(patience);
        patience = setTimeout(finish, 6000);
        flying = true;
      });
      on('ended', finish);
      on('error', finish);
      film.src = url;
      film.play().catch(finish);
    });
  }

  /** Moves the stage to a place: a flight to or from the sky, otherwise a fade. */
  async function travel(to: string | null) {
    const trip = ++journey;
    const current = () => trip === journey;
    const from = shown;
    pointed = null;
    hovered = null;
    if (to === from) {
      flying = false;
      film.pause();
      return;
    }
    if (to === TOWER) startTurn();
    if (to === null) startSky();
    const arriving = ready(still(to, small));
    if (!reducedMotion && (from === null || to === null)) {
      if (from === TOWER && turn && status === 'ready') await turn.home();
      if (from === null && sky && skyStatus === 'ready') await sky.home();
      if (!current()) return;
      await play(filmUrl((to ?? from)!, to === null), current);
    }
    await arriving;
    if (!current()) return;
    shown = to;
    await tick();
    flying = false;
  }

  function go(to: string | null, floor: number | null = null) {
    if (to === place && floor === selected) return;
    history.pushState(null, '', floor ? floorPath(floor) : placePath(to));
    arrive(to, floor);
  }

  function arrive(to: string | null, floor: number | null) {
    const moved = to !== place;
    place = to;
    selected = floor;
    setTitle();
    if (moved) void travel(to);
  }

  /** Real links, so places open in new tabs and work without JavaScript. */
  function follow(event: MouseEvent, to: string | null, floor: number | null = null) {
    if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    go(to, floor);
  }

  async function setLook(next: Look) {
    wanted = next;
    if (next === look) return;
    const loaded = await ready(still(shown, small, next));
    if (wanted !== next) return;
    if (!loaded) {
      wanted = look;
      return;
    }
    look = next;
    turn?.setLook(next);
    sky?.setLook(next);
    try {
      localStorage.setItem('look', next);
    } catch {}
  }

  /** Fetches a flight ahead of time, once someone shows interest in a block. */
  const fetched = new Set<string>();
  function prepare(id: string) {
    const url = filmUrl(id, false);
    if (reducedMotion || place || fetched.has(url)) return;
    fetched.add(url);
    void fetch(url).catch(() => fetched.delete(url));
  }

  $effect(() => {
    turn?.mark(shown === TOWER ? selected : null, hovered);
  });

  onMount(() => {
    small = matchMedia(SMALL_SCREEN).matches;
    reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
    try {
      const saved = FINISHED.find((id) => id === localStorage.getItem('look'));
      if (saved) void setLook(saved);
    } catch {}
    mounted = true;
    if (place === TOWER) startTurn();
    if (place === null) startSky();
    const back = () => arrive(...readUrl());
    addEventListener('popstate', back);
    return () => {
      journey++;
      removeEventListener('popstate', back);
      turn?.destroy();
      sky?.destroy();
    };
  });
</script>

<main class="page">
  <header class="px-5 pt-5 md:px-10 md:pt-8 lg:absolute lg:z-10">
    <a href="/" onclick={(e) => follow(e, null)} class="font-sign text-2xl leading-none tracking-wide uppercase md:text-3xl">
      {project.name}
    </a>
    <p class="mt-1 text-stone">{project.location}</p>
  </header>

  <div class="looks" class:invisible={!mounted} role="group" aria-label="Time of day">
    {#each LOOKS as { id, name } (id)}
      <button type="button" aria-pressed={wanted === id} disabled={flying || !FINISHED.includes(id)} onclick={() => setLook(id)}>{name}</button>
    {/each}
  </div>

  <div class="stage" bind:clientWidth={stageWidth} bind:clientHeight={stageHeight}>
    <div class="stills">
      {#each [{ at: shown, time: look }] as { at, time } (`${at} ${time}`)}
        <!-- The new picture fades in above the old one, which goes once it is covered. -->
        {@const pace = flying || reducedMotion ? 0 : 600}
        <picture style:z-index={raise()} in:fade={{ duration: pace }} out:fade={{ delay: pace, duration: 0 }}>
          <source media={SMALL_SCREEN} srcset={still(at, true, time)} />
          <img
            src={still(at, false, time)}
            alt={at ? `${nameOf(at)} at ${time}` : `${project.name} from the air at ${time}`}
            width="1600"
            height="1000"
            fetchpriority="high"
          />
        </picture>
      {/each}
    </div>

    <canvas bind:this={skyCanvas} class:ready={skyStatus === 'ready' && shown === null} aria-hidden="true"></canvas>
    {#if shown === null}
      <!-- The same places are links in the panel, for keyboards and screen readers. -->
      <svg class="sky" class:live={skyStatus === 'ready'} class:away={flying} viewBox={small ? '300 0 1000 1000' : '0 0 1600 1000'} preserveAspectRatio="xMidYMid slice" aria-hidden="true">
        {#each outlines as { id, points } (id)}
          <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
          <polygon
            points={points.map((p) => p.map((n) => n.toFixed(1)).join()).join(' ')}
            class:hot={pointed === id}
            onclick={() => go(id)}
          />
        {/each}
      </svg>
      {#each tags as { id, x, y } (id)}
        <span class="tag" class:hot={pointed === id} class:away={flying} style:transform="translate({x}px, {y}px) translate(-50%, -100%)" aria-hidden="true">
          {id === 'Club' ? 'Club house' : id}
        </span>
      {/each}
    {/if}

    <canvas bind:this={canvas} class:ready={status === 'ready' && shown === TOWER} aria-hidden="true"></canvas>
    <div bind:this={label} class="label" class:shown={status === 'ready' && shown === TOWER && marked} aria-hidden="true">
      Floor {marked ?? ''}
    </div>
    <!-- svelte-ignore a11y_media_has_caption -->
    <video bind:this={film} class:flying muted playsinline disablepictureinpicture preload="none" aria-hidden="true" tabindex="-1"></video>

    <div class="controls">
      {#if turning && !flying}
        <button type="button" aria-label="Turn left" onclick={() => turning?.turnBy(1 / 12)}>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg>
        </button>
        <span class="max-sm:hidden lg:hidden">Drag to turn</span>
        <span class="max-lg:hidden">Drag or scroll to turn</span>
        <button type="button" aria-label="Turn right" onclick={() => turning?.turnBy(-1 / 12)}>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" /></svg>
        </button>
      {/if}
    </div>
    <p class="note">Artist's impression</p>
  </div>

  <section class="panel" aria-label={place ? heading : 'Blocks'}>
    <a
      href="/"
      class="mb-3 inline-flex min-h-11 items-center self-start underline decoration-line underline-offset-4 hover:decoration-lamp"
      class:invisible={!place}
      class:max-lg:hidden={!place}
      onclick={(e) => follow(e, null)}
    >
      All blocks
    </a>
    <h1 class="font-sign text-5xl leading-none text-balance lg:text-6xl">{heading}</h1>
    <p class="mt-3 max-w-[38ch] text-stone" aria-live="polite">
      {#if selected}
        The floor plan and flat details for floor {selected} will appear here once they are added.
      {:else if place === TOWER}
        {total} floors above the parking level. Pick one below{status === 'failed' ? '' : ', or tap it on the tower'}.
      {:else if place === 'Club'}
        Beside Block F, with its own lawn in front.
      {:else if place}
        Details for {nameOf(place)} will appear here once they are added.
      {:else}
        Pick one below, or tap it in the picture, to fly down to it.
      {/if}
    </p>

    {#if place === TOWER}
      <nav class="mt-6 grid grid-cols-6 gap-2 lg:grid-cols-3" aria-label="Choose a floor">
        {#each floors as floor (floor)}
          <a
            href={floorPath(floor)}
            class="key"
            class:hot={hovered === floor}
            aria-label="Floor {floor}"
            aria-current={selected === floor ? 'page' : undefined}
            onclick={(e) => follow(e, TOWER, floor)}
            onpointerenter={(e) => e.pointerType === 'mouse' && (hovered = floor)}
            onpointerleave={() => (hovered = null)}
          >
            {floor}
          </a>
        {/each}
      </nav>
    {:else}
      <nav class="mt-6 grid grid-cols-6 gap-2 lg:grid-cols-3" aria-label="Choose a block">
        {#each project.places as { id, name } (id)}
          <a
            href={placePath(id)}
            class="key"
            class:wide={id === 'Club'}
            class:hot={pointed === id}
            aria-label={name}
            aria-current={place === id ? 'page' : undefined}
            onclick={(e) => follow(e, id)}
            onpointerenter={(e) => {
              if (e.pointerType !== 'mouse') return;
              pointed = id;
              prepare(id);
            }}
            onpointerleave={() => (pointed = null)}
          >
            {id === 'Club' ? name : id}
          </a>
        {/each}
      </nav>
    {/if}
  </section>
</main>

<style>
  .page {
    position: relative;
    min-height: 100dvh;
    display: flex;
    flex-direction: column;
    background: linear-gradient(#0b1428, #182c56 60%, #26365a 80%, #1b2330);
  }
  .stage {
    position: relative;
    height: 52dvh;
    min-height: 320px;
    overflow: hidden;
  }
  /* Keeps the title readable and softens the top edge of the picture. */
  .stage::after {
    content: '';
    position: absolute;
    inset: 0 0 auto;
    height: 7%;
    background: linear-gradient(#0b1428, #0b142800);
    pointer-events: none;
  }
  .panel {
    padding: 1.25rem 1.25rem calc(1.5rem + env(safe-area-inset-bottom));
    background: var(--color-night);
    flex: 1;
  }
  canvas,
  video,
  .sky,
  .stills,
  picture,
  picture img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
  }
  picture img,
  video {
    object-fit: cover;
  }
  .stills {
    isolation: isolate;
  }
  video {
    visibility: hidden;
    pointer-events: none;
  }
  video.flying {
    visibility: visible;
  }
  .sky polygon {
    fill: #ffcb6b00;
    stroke: #ffcb6b00;
    stroke-width: 3;
    stroke-linejoin: round;
    cursor: pointer;
    transition:
      fill 150ms ease-out,
      stroke 150ms ease-out;
  }
  /* Once the picture can turn, it handles the pointer itself. */
  .sky.live {
    pointer-events: none;
  }
  .sky polygon.hot {
    fill: #ffcb6b47;
    stroke: var(--color-lamp);
  }
  .tag {
    position: absolute;
    top: 0;
    left: 0;
    min-width: 1.9rem;
    padding: 0.2rem 0.55rem;
    border-radius: 4px;
    background: #0e1522d9;
    font-weight: 500;
    text-align: center;
    white-space: nowrap;
    pointer-events: none;
    transition:
      background-color 150ms ease-out,
      color 150ms ease-out;
  }
  .tag.hot {
    background: var(--color-lamp);
    color: #1d1508;
  }
  .away {
    visibility: hidden;
  }
  .looks {
    display: flex;
    margin: 0.9rem 1.25rem;
    padding: 0.2rem;
    border-radius: 8px;
    background: #0e1522d9;
  }
  .looks button {
    flex: 1;
    min-height: 2.5rem;
    padding: 0 0.85rem;
    border-radius: 6px;
    cursor: pointer;
    transition: background-color 150ms ease-out;
  }
  .looks button:disabled:not([aria-pressed='true']) {
    opacity: 0.45;
    cursor: default;
  }
  .looks button:hover:enabled:not([aria-pressed='true']) {
    background: var(--color-dusk);
  }
  .looks button[aria-pressed='true'] {
    background: var(--color-lamp);
    color: #1d1508;
  }
  canvas {
    opacity: 0;
    visibility: hidden;
    cursor: grab;
  }
  canvas.ready {
    opacity: 1;
    visibility: visible;
  }
  canvas:active {
    cursor: grabbing !important;
  }
  .controls {
    position: absolute;
    bottom: 0.75rem;
    right: 1rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
    white-space: nowrap;
    text-shadow: 0 1px 6px #000a;
  }
  @media (min-width: 640px) {
    .controls {
      right: 50%;
      translate: 50%;
    }
  }
  .controls button {
    display: grid;
    place-items: center;
    width: 2.75rem;
    height: 2.75rem;
    border-radius: 50%;
    background: #0e1522cc;
    cursor: pointer;
    transition:
      background-color 150ms ease-out,
      transform 120ms ease-out;
  }
  .controls button:hover {
    background: var(--color-line);
  }
  .controls button:active {
    transform: scale(0.94);
  }
  .controls svg {
    width: 1.25rem;
    fill: none;
    stroke: currentColor;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .note {
    position: absolute;
    left: 1.25rem;
    bottom: 1.25rem;
    font-size: 0.875rem;
    text-shadow: 0 1px 6px #000c;
    pointer-events: none;
  }
  .label {
    position: absolute;
    top: 0;
    left: 0;
    padding: 0.3rem 0.65rem;
    border-radius: 4px;
    background: var(--color-lamp);
    color: #1d1508;
    font-weight: 500;
    white-space: nowrap;
    pointer-events: none;
    opacity: 0;
    transition: opacity 150ms ease-out;
  }
  .label.shown {
    opacity: 1;
  }
  .key {
    display: grid;
    place-items: center;
    min-height: 3rem;
    border-radius: 6px;
    background: var(--color-dusk);
    font-family: var(--font-sign);
    font-size: 1.5rem;
    line-height: 1;
    font-variant-numeric: tabular-nums;
    transition:
      background-color 150ms ease-out,
      transform 120ms ease-out;
  }
  .key.wide {
    grid-column: 1 / -1;
  }
  .key.hot {
    background: var(--color-line);
  }
  .key:active {
    transform: scale(0.96);
  }
  .key[aria-current] {
    background: var(--color-lamp);
    color: #1d1508;
  }
  @media (min-width: 1024px) {
    .looks {
      position: absolute;
      z-index: 1;
      top: 2rem;
      right: 26rem;
      margin: 0;
    }
    .page {
      display: grid;
      grid-template-columns: 1fr 24rem;
    }
    .stage {
      height: 100dvh;
      min-height: 560px;
    }
    .stage::after {
      height: 26%;
      background: linear-gradient(#0b1428b3, #0b142800);
    }
    .panel {
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: stretch;
      padding: 2.5rem;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .controls button,
    .label,
    .key {
      transition: none;
    }
  }
</style>
