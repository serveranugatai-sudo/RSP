<script lang="ts">
  import { onMount, tick, untrack } from 'svelte';
  import { cubicOut } from 'svelte/easing';
  import { crossfade, fade, fly } from 'svelte/transition';
  import { blendAt, HOURS, nearest, toneAt, type Hour } from '../lib/day';
  import { Daylight } from '../lib/daylight.svelte';
  import project from '../lib/project.json';
  import flat from '../lib/flat-1105.json';
  import { blockCamera, contains, skyCamera, towerCamera, type Camera, type Point } from '../lib/camera';
  import { outlinesFrom, placeAt } from '../lib/sky';
  import SiteMap from './SiteMap.svelte';
  import TimeBar from './TimeBar.svelte';
  import { BODIES, createTurn, flatOutline, floorAt, isTall, pictureUrl, viewUrl, type Tall, type Turn } from '../lib/turn';

  let { initialPlace = null, initialFloor = null }: { initialPlace?: string | null; initialFloor?: number | null } = $props();

  /** Phones get lighter, squarer images. */
  const SMALL_SCREEN = '(max-width: 480px)';
  /** The block with a finished flat. Its turning view stays, once opened; those of the others go when you leave. */
  const TOWER = 'F';
  /** It turns too. Flights land beside it, and then it turns to show its front. */
  const CLUB = 'Club';
  const CLUB_FRONT = -5 / 36;

  const nameOf = (id: string) => project.places.find((place) => place.id === id)?.name ?? '';

  // svelte-ignore state_referenced_locally
  let place = $state<string | null>(initialPlace);
  // svelte-ignore state_referenced_locally
  let selected = $state<number | null>(initialFloor);
  let hovered = $state<number | null>(null);
  let pointed = $state<string | null>(null);
  const total = $derived(isTall(place) ? BODIES[place].floors : 0);
  const floors = $derived(Array.from({ length: total }, (_, i) => total - i));
  const day = new Daylight();
  /** Flights exist for whole pictures only, so the sun waits at the nearest one meanwhile. */
  let held = $state<number | null>(null);
  const moment = $derived(held ?? day.moment);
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
  let clubCanvas = $state.raw<HTMLCanvasElement>();
  let film: HTMLVideoElement;
  let label: HTMLElement;
  let blockTurn = $state.raw<Turn>();
  let blockStatus = $state<'loading' | 'ready' | 'failed'>('loading');
  let turn = $state.raw<Turn>();
  let sky = $state.raw<Turn>();
  let club = $state.raw<Turn>();
  let skyStatus = $state<'loading' | 'ready' | 'failed'>('loading');
  let clubStatus = $state<'loading' | 'ready' | 'failed'>('loading');
  let outlines = $state.raw(outlinesFrom(skyCamera(0)));
  /** Where each turning view is seen from now, for the small map. */
  let cameras = $state.raw({ sky: skyCamera(0), tower: towerCamera(0), club: blockCamera('Club', 0) });
  let blockView = $state.raw<{ id: string; camera: Camera } | null>(null);
  /** People who have turned a view once need no more telling. */
  let turned = $state(false);
  let reducedMotion = false;
  let journey = 0;
  let layer = 0;
  const raise = () => ++layer;

  /** The gold marker slides from the old choice to the new one. */
  const [leave, land] = crossfade({ duration: () => (reducedMotion ? 0 : 320), easing: cubicOut });

  const marked = $derived(hovered ?? selected);
  const floorPath = (id: string, floor: number) => (id === TOWER ? `/floor/${floor}/` : `/block/${id.toLowerCase()}/floor/${floor}/`);
  const placePath = (id: string | null) => (id ? `/block/${id.toLowerCase()}/` : '/');
  const still = (id: string | null, isSmall: boolean, hour: Hour) =>
    viewUrl(hour, (id ?? 'sky') as Tall, 0, isSmall);
  /** Still pictures on the stage, once loaded: one, and how much of a later one lies over it. */
  let light = $state.raw<{ at: string | null; from: Hour; to: Hour; share: number } | null>(null);
  const sunny = $derived(day.time > day.sun[0] - 0.1 && day.time < day.sun[1] + 0.1);
  const thumb = (id: string) => `/thumbs/${sunny ? 'day' : 'night'}/${id}.webp`;
  const camera = $derived(shown === null ? cameras.sky : shown === TOWER ? cameras.tower : shown === CLUB ? cameras.club : blockView?.id === shown ? blockView.camera : blockCamera(shown, 0));
  /** The view on the stage, if it can be turned. */
  const turning = $derived.by(() => {
    if (shown === null) return skyStatus === 'ready' ? sky : undefined;
    if (shown === TOWER) return status === 'ready' ? turn : undefined;
    if (shown === CLUB) return clubStatus === 'ready' ? club : undefined;
    return blockStatus === 'ready' ? blockTurn : undefined;
  });
  /** Floors light up on the building itself. */
  const lively = $derived(!!turning && isTall(shown));
  const stuck = $derived((place === TOWER ? status : blockStatus) === 'failed');
  const hasFlat = $derived(place === TOWER && selected === flat.floor);
  const heading = $derived(selected ? `Floor ${selected}` : place ? nameOf(place) : 'Choose your block');

  /** The ground walk starts beside the block on show, if it passes there. */
  const WALKS: Record<string, { href: string; name: string; about: string }> = {
    [TOWER]: { href: '/tour/#to-block-f', name: 'Walk to the lobby', about: 'Along the lane and in through the porch' },
    E: { href: '/tour/#temple', name: 'Walk by Block E', about: 'From the temple court' },
    C: { href: '/tour/#ramp-side', name: 'Walk by Block C', about: 'From beside its parking' },
    B: { href: '/tour/#gate-2', name: 'Walk by Block B', about: 'From inside Gate 2' },
    D: { href: '/tour/#block-d', name: 'Walk by Block D', about: 'From the lane beside it' },
    [CLUB]: { href: '/tour/#club-lawn', name: 'Walk to the pool', about: 'Past the lawn and the Club house' },
  };
  const walk = $derived((place && WALKS[place]) || { href: '/tour/', name: 'Walk in from Gate 3', about: "Past the temple to Block F's lobby" });

  /** Where the finished flat is on the building, while its floor is chosen. */
  const flatPath = `/flat/${flat.id}/`;
  const flatOn = (camera: Camera) => flatOutline(camera, flat.floor, flat.outside as Point[]);
  let overFlat = $state(false);
  const home = $derived(shown === TOWER && status === 'ready' && selected === flat.floor && !flying ? flatOn(cameras.tower) : []);
  const homeTag = $derived.by(() => {
    if (!home.length || !stageWidth) return null;
    const scale = Math.max(stageWidth / (small ? 1000 : 1600), stageHeight / 1000);
    const x = home.reduce((sum, p) => sum + p[0], 0) / home.length;
    return { x: Math.min(Math.max((x - 800) * scale + stageWidth / 2, 60), stageWidth - 60), y: (Math.min(...home.map((p) => p[1])) - 500) * scale + stageHeight / 2 };
  });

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
    const [, id, level] = location.pathname.match(/^\/block\/(\w+)(?:\/floor\/(\d+))?\/?$/) ?? [];
    return [project.places.find((p) => p.id.toLowerCase() === id)?.id ?? null, level ? Number(level) : null];
  }

  function setTitle() {
    document.title = place ? `${heading}, ${selected && place !== TOWER ? `${nameOf(place)}, ` : ''}${project.name}` : `${project.name}, Ranchi`;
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

  function placeLabel(x: number, y: number) {
    const limit = stageWidth - label.offsetWidth - 8;
    const top = small ? 24 : 92; // Clear of the row of blocks.
    label.style.transform = `translate(${Math.min(x + 10, limit)}px, ${Math.max(y, top)}px) translateY(-50%)`;
  }

  /** Blocks A to E share one canvas, made anew for each, so a phone never holds more than it needs. */
  const startBlock = (id: Tall) => (node: HTMLCanvasElement) =>
    untrack(() => {
      blockStatus = 'loading';
      try {
        const made = createTurn<number>({
          scene: id,
          moment,
          canvas: node,
          small,
          reducedMotion,
          pick: (camera, x, y) => floorAt(camera, id, x, y),
          onHover: (floor) => (hovered = floor),
          onSelect: (floor) => go(id, floor),
          onMove: (camera) => (blockView = { id, camera }),
          onLabel: placeLabel,
          onReady: () => (blockStatus = 'ready'),
          onError: () => (blockStatus = 'failed'),
        });
        blockTurn = made;
        return () => {
          made.destroy();
          if (blockTurn === made) blockTurn = undefined;
        };
      } catch (error) {
        console.error('Turning view unavailable', error);
        blockStatus = 'failed';
      }
    });

  function startTurn() {
    if (turn || status === 'failed') return;
    try {
      turn = createTurn({
        scene: TOWER,
        moment,
        canvas,
        small,
        reducedMotion,
        pick: (camera, x, y) => (selected === flat.floor && contains(flatOn(camera), x, y) ? 'flat' : floorAt(camera, TOWER, x, y)),
        onHover: (spot) => {
          overFlat = spot === 'flat';
          hovered = spot === 'flat' ? flat.floor : spot;
        },
        onSelect: (spot) => (spot === 'flat' ? location.assign(flatPath) : go(TOWER, spot)),
        onMove: (tower) => (cameras = { ...cameras, tower }),
        onLabel: (x, y) => shown === TOWER && placeLabel(x, y),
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
        moment,
        canvas: skyCanvas,
        small,
        reducedMotion,
        pick: placeAt,
        onHover: (id) => {
          pointed = id;
          if (id) prepare(id);
        },
        onSelect: (id) => go(id),
        onMove: (sky) => {
          outlines = outlinesFrom(sky);
          cameras = { ...cameras, sky };
        },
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

  function startClub() {
    if (club || clubStatus === 'failed' || !clubCanvas) return;
    try {
      club = createTurn({
        scene: CLUB,
        moment,
        canvas: clubCanvas,
        small,
        reducedMotion,
        pick: () => null,
        onHover: () => {},
        onSelect: () => {},
        onMove: (club) => (cameras = { ...cameras, club }),
        onReady: () => (clubStatus = 'ready'),
        onError: () => (clubStatus = 'failed'),
      });
    } catch (error) {
      console.error('Turning view unavailable', error);
      clubStatus = 'failed';
    }
  }

  const filmUrl = (id: string, back: boolean) => pictureUrl(HOURS[nearest(moment)], small, `fly-${id}${back ? '-back' : ''}.mp4`);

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

  /** Block F and the club house have flights that match their pictures; elsewhere the view fades over. */
  const flies = (id: string | null) => (id === TOWER || id === CLUB) && !reducedMotion;

  /** Moves the stage to a place: a flight to or from the sky, otherwise a fade. */
  async function travel(to: string | null) {
    const trip = ++journey;
    const current = () => trip === journey;
    const from = shown;
    pointed = null;
    hovered = null;
    if (to === from) {
      flying = false;
      held = null;
      film.pause();
      return;
    }
    if (to === TOWER) startTurn();
    if (to === null) startSky();
    if (to === CLUB) startClub();
    const flight = (from === null || to === null) && flies(to ?? from);
    if (flight) held = nearest(day.moment);
    const mix = blendAt(moment);
    const arriving = Promise.all([mix.from, ...(mix.share ? [mix.to] : [])].map((hour) => ready(still(to, small, hour))));
    if (flight) {
      if (from === null && sky && skyStatus === 'ready') await sky.home();
      if (from === TOWER && turn && status === 'ready') await turn.home();
      if (from === CLUB && club && clubStatus === 'ready') await club.home();
      if (!current()) return;
      // A view left mid-turn waits at the front, where the flight lands.
      if (to === TOWER && status === 'ready') void turn?.home();
      if (to === CLUB && clubStatus === 'ready') void club?.home();
      await play(filmUrl((to ?? from)!, to === null), current);
    }
    await arriving;
    if (!current()) return;
    shown = to;
    await tick();
    flying = false;
    held = null;
  }

  function go(to: string | null, floor: number | null = null) {
    if (to === place && floor === selected) return;
    history.pushState(null, '', to && floor ? floorPath(to, floor) : placePath(to));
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

  /** Someone is about to move the sun, so fetch what the bar will need. */
  let prepared: string | null = null;
  function prepareDay() {
    const key = `day ${shown}`;
    if (prepared === key) return;
    prepared = key;
    if (turning) turning.prepareDay();
    else HOURS.forEach((hour) => void ready(still(shown, small, hour)));
  }

  /** Fetches a flight ahead of time, once someone shows interest in a block. */
  const fetched = new Set<string>();
  function prepare(id: string) {
    const url = filmUrl(id, false);
    if (!flies(id) || place || fetched.has(url)) return;
    fetched.add(url);
    void fetch(url).catch(() => fetched.delete(url));
  }

  $effect(() => {
    turn?.mark(shown === TOWER ? selected : null, shown === TOWER ? hovered : null);
  });

  $effect(() => {
    blockTurn?.mark(shown === place ? selected : null, hovered);
  });

  $effect(() => {
    blockTurn?.setMoment(moment);
    turn?.setMoment(moment);
    sky?.setMoment(moment);
    club?.setMoment(moment);
  });

  $effect(() => {
    turn?.[shown === TOWER ? 'stay' : 'rest']();
    sky?.[shown === null ? 'stay' : 'rest']();
    club?.[shown === CLUB ? 'stay' : 'rest']();
  });

  $effect(() => {
    if (shown === CLUB && clubStatus === 'ready' && !flying) club?.face(CLUB_FRONT);
  });

  // Still pictures change once the new ones have loaded, so the stage is never empty.
  $effect(() => {
    if (!mounted) return;
    const next = { at: shown, ...blendAt(moment) };
    if (turning && light?.at === shown) return; // The turning view covers them.
    let current = true;
    const hours = [...(next.share < 1 ? [next.from] : []), ...(next.share ? [next.to] : [])];
    void Promise.all(hours.map((hour) => ready(still(next.at, small, hour)))).then(() => current && (light = next));
    return () => (current = false);
  });

  onMount(() => {
    small = matchMedia(SMALL_SCREEN).matches;
    reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const stopClock = day.start();
    mounted = true;
    if (place === TOWER) startTurn();
    if (place === null) startSky();
    if (place === CLUB) startClub();
    const back = () => arrive(...readUrl());
    addEventListener('popstate', back);
    return () => {
      journey++;
      stopClock();
      removeEventListener('popstate', back);
      turn?.destroy();
      sky?.destroy();
      club?.destroy();
    };
  });
</script>

<main class="page">
  <header>
    <a href="/" onclick={(e) => follow(e, null)}>{project.name}</a>
    <p>{project.location}</p>
  </header>

  <!-- svelte-ignore a11y_no_static_element_interactions -->
  <div class="stage" style:--tone={toneAt(moment)} onpointerdown={() => (turned = true)} onwheel={() => (turned = true)} bind:clientWidth={stageWidth} bind:clientHeight={stageHeight}>
    <div class="stills">
      {#if light}
        {#each [light.at] as at (at)}
          <!-- The new place fades in above the old one, which goes once it is covered. -->
          {@const pace = flying || reducedMotion ? 0 : 600}
          <div class="place" style:z-index={raise()} in:fade={{ duration: pace }} out:fade={{ delay: pace, duration: 0 }}>
            {#each HOURS as hour (hour)}
              {#if hour === light.from || hour === light.to}
                {@const share = hour === light.to ? light.share : 1}
                <img
                  src={still(at, small, hour)}
                  alt={hour === light.from ? (at ? nameOf(at) : `${project.name} from the air`) : ''}
                  width="1600"
                  height="1000"
                  style:z-index={hour === light.to ? 1 : 0}
                  style:opacity={share}
                />
              {/if}
            {/each}
          </div>
        {/each}
      {/if}
      <noscript><img src={still(initialPlace, false, 'forenoon')} alt={initialPlace ? nameOf(initialPlace) : `${project.name} from the air`} width="1600" height="1000" /></noscript>
    </div>

    <canvas bind:this={skyCanvas} class:ready={skyStatus === 'ready' && shown === null} aria-hidden="true"></canvas>
    <canvas bind:this={clubCanvas} class:ready={clubStatus === 'ready' && shown === CLUB} aria-hidden="true"></canvas>
    {#if shown === null}
      <!-- The same places are links in the menu, for keyboards and screen readers. -->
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
    {#if mounted && isTall(shown) && shown !== TOWER}
      {#key shown}
        <canvas {@attach startBlock(shown)} class:ready={blockStatus === 'ready'} aria-hidden="true"></canvas>
      {/key}
    {/if}
    <div bind:this={label} class="label" class:shown={lively && marked && !(small && homeTag)} aria-hidden="true">
      Floor {marked ?? ''}
    </div>
    {#if homeTag}
      <svg class="home" class:hot={overFlat} viewBox={small ? '300 0 1000 1000' : '0 0 1600 1000'} preserveAspectRatio="xMidYMid slice" aria-hidden="true">
        <polygon points={home.map((p) => p.map((n) => n.toFixed(1)).join()).join(' ')} />
      </svg>
      <!-- The menu has the same link, for keyboards and screen readers. -->
      <a class="home-tag" class:hot={overFlat} href={flatPath} tabindex="-1" aria-hidden="true" style:transform="translate({homeTag.x}px, {homeTag.y}px) translate(-50%, -100%) translateY(-0.5rem)">Flat {flat.id}</a>
    {/if}
    <!-- svelte-ignore a11y_media_has_caption -->
    <video bind:this={film} class:flying muted playsinline disablepictureinpicture preload="none" aria-hidden="true" tabindex="-1"></video>

    {#if turning && !flying}
      <div class="turns">
        {#if !turned}<p class="hint" out:fade={{ duration: 200 }}>Drag to look round</p>{/if}
        <button type="button" class="turn" aria-label="Turn left" onclick={() => turning?.turnBy(1 / 12)}>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg>
        </button>
        <button type="button" class="turn" aria-label="Turn right" onclick={() => turning?.turnBy(-1 / 12)}>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" /></svg>
        </button>
      </div>
    {/if}

    <div class="map">
      <SiteMap current={place} {pointed} {camera} onpoint={(id) => (pointed = id)} onpick={(id) => go(id)} />
    </div>
    <p class="note">Artist's impression. <a href="https://www.openstreetmap.org/copyright">Map data © OpenStreetMap contributors</a></p>
  </div>

  <!-- Over the picture on a wide screen, each part in its own corner; under it on a phone. -->
  <div class="menus">
    <section class="title" aria-label={place ? heading : 'Blocks'}>
      {#key place}
        <div in:fly={{ y: 14, duration: mounted && !reducedMotion ? 420 : 0 }}>
          <h1>{heading}</h1>
          <p class="about" aria-live="polite">
            {#if hasFlat}
              Flat {flat.id} is ready to walk through.
            {:else if selected && place !== TOWER}
              {nameOf(place!)}. The flat plans for this one are not here yet.
            {:else if selected}
              The flat plans for this one are not here yet.
            {:else if total}
              {total} floors. Pick one{stuck ? '' : ' here or on the building'}.
            {:else if place === CLUB}
              Beside Block F, with a pool and its own lawn.
            {:else}
              Pick one to see it up close.
            {/if}
          </p>
        </div>
      {/key}
      {#if !place}
        <a href="/guided/" class="flat guided">
          <span class="pic"><img src="/tour/guided.webp" alt="" width="4" height="3" /><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4.8v14.4L19.5 12z" /></svg></span>
          <span><strong>Guided tour</strong><small>Two minutes, it plays by itself</small></span>
        </a>
      {/if}
      {#if !selected}
        <a href={walk.href} class="flat">
          <img src="/tour/card.webp" alt="" width="4" height="3" />
          <span><strong>{walk.name}</strong><small>{walk.about}</small></span>
        </a>
      {:else if hasFlat}
        <a href="/flat/{flat.id}/" class="flat">
          <img src="/flat/{flat.id}/card.webp" alt="" width="4" height="3" />
          <span><strong>Flat {flat.id}</strong><small>{flat.type}. Step in and look round</small></span>
        </a>
      {/if}
    </section>

    {#if place && total}
      <nav class="floors" aria-label="Choose a floor">
        {#each floors as floor (floor)}
          <a
            href={floorPath(place, floor)}
            class:hot={hovered === floor}
            aria-label="Floor {floor}"
            aria-current={selected === floor ? 'page' : undefined}
            onclick={(e) => follow(e, place, floor)}
            onpointerenter={(e) => e.pointerType === 'mouse' && (hovered = floor)}
            onpointerleave={() => (hovered = null)}
          >
            {#if selected === floor}<i in:land={{ key: 'floor' }} out:leave={{ key: 'floor' }}></i>{/if}<span>{floor}</span>
          </a>
        {/each}
      </nav>
    {/if}

    <nav class="blocks" aria-label="Choose a block">
      <a href="/" aria-label="All blocks from the air" aria-current={place ? undefined : 'page'} onclick={(e) => follow(e, null)}>
        {#if !place}<i in:land={{ key: 'block' }} out:leave={{ key: 'block' }}></i>{/if}<span>All</span>
      </a>
      {#each project.places as { id, name, about } (id)}
        <a
          href={placePath(id)}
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
          {#if place === id}<i in:land={{ key: 'block' }} out:leave={{ key: 'block' }}></i>{/if}<span>{id === CLUB ? 'Club house' : id}</span>
          <span class="peek" aria-hidden="true">
            <img src={thumb(id)} alt="" width="4" height="3" loading="lazy" />
            <strong>{name}</strong><small>{about}</small>
          </span>
        </a>
      {/each}
    </nav>

    <TimeBar {day} hidden={!mounted} onready={prepareDay} />
  </div>
</main>

<style>
  /* The picture fills the screen. On a phone the menus sit in one strip below it. */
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
    max-width: calc(100% - 8rem);
    color: #fff;
    text-shadow: 0 1px 10px #000a;
    pointer-events: none;
  }
  header a {
    pointer-events: auto;
    font-family: var(--font-sign);
    font-size: 1.5rem;
    line-height: 1;
    text-wrap: balance;
  }
  header a:focus-visible {
    outline-color: #fff;
  }
  header p {
    margin-top: 0.3rem;
    font-size: 0.875rem;
    line-height: 1.3;
  }
  .stage {
    position: relative;
    overflow: hidden;
    background: #a3937f;
  }
  /* Keeps the words readable on a bright sky. */
  .stage::after {
    content: '';
    position: absolute;
    inset: 0 0 auto;
    height: 8rem;
    background: linear-gradient(#0f0c0a99, #0f0c0a00);
    pointer-events: none;
  }
  .menus {
    position: relative;
    z-index: 2;
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 0.7rem;
    padding: 0.8rem 0.9rem calc(0.6rem + env(safe-area-inset-bottom));
    background: var(--bg);
  }
  .menus,
  .floors,
  .blocks,
  .flat,
  .turn {
    transition: background-color 500ms ease-out;
  }

  .title {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
  }
  h1 {
    font-family: var(--font-sign);
    font-size: 1.875rem;
    line-height: 1;
    text-wrap: balance;
  }
  .about {
    margin-top: 0.25rem;
    color: var(--quiet);
    font-size: 0.9375rem;
    line-height: 1.35;
    text-wrap: balance;
  }
  /* On a phone the way into the flat is a button. */
  .flat {
    flex: none;
    display: flex;
    align-items: center;
    min-height: 2.75rem;
    padding: 0 1rem;
    border-radius: 2rem;
    background: var(--gold);
    color: var(--on-lamp);
  }
  .flat .pic,
  .flat img,
  .flat small {
    display: none;
  }
  /* On a phone the two ways in share a row under the heading. */
  .title:has(.guided) {
    flex-wrap: wrap;
    gap: 0.6rem;
  }
  .title:has(.guided) > div {
    width: 100%;
  }
  .title:has(.guided) .flat {
    flex: 1 0 auto;
    justify-content: center;
  }
  .guided ~ .flat {
    background: #ffffff1f;
    color: inherit;
  }
  strong {
    font-family: var(--font-sign);
    font-weight: 600;
  }
  .flat strong {
    font-size: 1.25rem;
    line-height: 1.1;
  }

  .floors,
  .blocks {
    display: flex;
    font-family: var(--font-sign);
    font-size: 1.25rem;
    line-height: 1;
    font-variant-numeric: tabular-nums;
    overflow-x: auto;
    scrollbar-width: none;
  }
  .floors {
    gap: 0.4rem;
    margin-inline: -0.9rem;
    padding-inline: 0.9rem;
  }
  .floors a,
  .blocks a {
    display: grid;
    place-items: center;
    flex: 1 0 auto;
    min-width: 2.5rem;
    height: 2.75rem;
    border-radius: 0.5rem;
    transition: background-color 150ms ease-out;
  }
  .floors a {
    min-width: 2.75rem;
    background: var(--raised);
  }
  .blocks {
    border-radius: 0.6rem;
    background: var(--raised);
  }
  .blocks a {
    min-width: 0;
    padding-inline: 0.3rem;
  }
  .floors a.hot,
  .blocks a.hot {
    background: var(--line);
  }
  .floors a,
  .blocks a {
    position: relative;
    isolation: isolate;
  }
  .floors i,
  .blocks i {
    position: absolute;
    z-index: -1;
    inset: 0;
    border-radius: inherit;
    background: var(--gold);
    box-shadow:
      inset 0 1px 0 #fff8,
      0 2px 14px #e9bd6c59;
  }
  .floors a[aria-current],
  .blocks a[aria-current] {
    color: var(--on-lamp);
  }
  .floors a:focus-visible,
  .blocks a:focus-visible {
    outline-offset: -3px;
  }
  .floors a[aria-current]:focus-visible,
  .blocks a[aria-current]:focus-visible {
    outline-color: var(--on-lamp);
  }
  .peek {
    display: none;
  }

  canvas,
  video,
  .sky,
  .stills,
  .place,
  .stills img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
  }
  .stills img,
  video {
    object-fit: cover;
  }
  .stills,
  .place {
    isolation: isolate;
  }
  video {
    visibility: hidden;
    pointer-events: none;
  }
  video.flying {
    visibility: visible;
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
  .sky polygon {
    fill: #e9bd6c00;
    stroke: #e9bd6c00;
    stroke-width: 3;
    stroke-linejoin: round;
    cursor: pointer;
    transition:
      fill 150ms ease-out,
      stroke 150ms ease-out;
  }
  /* Once the picture can turn, it handles the pointer itself. */
  .stage > :is(.stills, canvas, video) {
    filter: var(--tone);
    transition: filter 500ms linear;
  }
  .sky.live {
    pointer-events: none;
  }
  .home {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
  }
  .home polygon {
    fill: #ffffff1f;
    stroke: #fff;
    stroke-width: 3.5;
    stroke-linejoin: round;
    filter: drop-shadow(0 0 5px #000a);
    transition: fill 150ms ease-out;
  }
  .home.hot polygon {
    fill: #ffffff52;
  }
  .home-tag {
    position: absolute;
    top: 0;
    left: 0;
    padding: 0.35rem 0.8rem;
    border-radius: 0.6rem;
    background: #fff;
    box-shadow: 0 3px 14px #0007;
    color: #231d17;
    font-weight: 500;
    white-space: nowrap;
  }
  .home-tag::before {
    content: '';
    position: absolute;
    inset: -0.5rem -0.2rem;
  }
  .home-tag:hover,
  .home-tag.hot {
    background: var(--color-lamp);
  }
  .sky polygon.hot {
    fill: #e9bd6c47;
    stroke: var(--color-lamp);
  }
  .tag,
  .label {
    position: absolute;
    top: 0;
    left: 0;
    border-radius: 0.5rem;
    font-weight: 500;
    white-space: nowrap;
    pointer-events: none;
  }
  .tag {
    min-width: 2rem;
    padding: 0.2rem 0.6rem;
    background: #16120ee0;
    box-shadow: var(--rim);
    text-align: center;
    transition:
      background-color 150ms ease-out,
      color 150ms ease-out;
  }
  .tag.hot,
  .label {
    background: var(--color-lamp);
    color: var(--on-lamp);
  }
  .label {
    padding: 0.3rem 0.7rem;
    opacity: 0;
    transition: opacity 150ms ease-out;
  }
  .label.shown {
    opacity: 1;
  }
  .away {
    visibility: hidden;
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
  .turn svg {
    width: 1.25rem;
    fill: none;
    stroke: currentColor;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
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
    width: 5.5rem;
    border-radius: 50%;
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
    max-width: calc(100% - 8.5rem);
    font-size: 0.8125rem;
    line-height: 1.25;
    color: #fff;
    text-shadow: 0 1px 6px #000c;
    pointer-events: none;
  }
  .note a {
    pointer-events: auto;
  }
  .note a:hover {
    text-decoration: underline;
  }

  /* Wide screens, and phones held sideways: menus float in the corners and the middle stays clear. */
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
      background: radial-gradient(46rem 26rem at 0 0, #0f0c0acc, #0f0c0a00);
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
    .floors,
    .blocks,
    .menus > :global(.sun) {
      position: absolute;
      z-index: 2;
    }
    .title {
      top: calc(var(--edge) + 4.6rem);
      left: calc(var(--edge) + env(safe-area-inset-left));
      display: block;
      width: 19rem;
      color: #fff;
      text-shadow: 0 0 3px #000b, 0 1px 10px #000b;
      pointer-events: none;
    }
    h1 {
      font-size: 3.25rem;
    }
    .about {
      margin-top: 0.5rem;
      color: #fff;
      font-size: 1rem;
      line-height: 1.4;
    }
    .flat {
      gap: 0.85rem;
      margin-top: 1rem;
      padding: 0.45rem;
      border-radius: 1rem;
      color: var(--ink);
      text-shadow: none;
      pointer-events: auto;
    }
    .title:has(.guided) .flat {
      justify-content: flex-start;
    }
    .guided ~ .flat {
      margin-top: 0.6rem;
    }
    .pic {
      position: relative;
    }
    .flat .pic {
      display: block;
    }
    .pic svg {
      position: absolute;
      inset: 0;
      width: 2rem;
      margin: auto;
      padding: 0.45rem;
      border-radius: 50%;
      background: #0f0c0a99;
      fill: #fff;
      stroke: none;
    }
    .flat img {
      display: block;
      width: 6rem;
      aspect-ratio: 4 / 3;
      object-fit: cover;
      border-radius: 0.45rem;
    }
    .flat:hover {
      background: var(--glass-hot);
    }
    .flat strong {
      font-size: 1.5rem;
    }
    .flat small,
    .peek small {
      display: block;
      font-family: var(--font-sans);
      font-size: 0.9375rem;
      line-height: 1.3;
      color: var(--mist);
    }

    /* The frost lies on a layer below the blocks, so the peek can have its own. */
    .blocks::before,
    .peek,
    .floors,
    .flat {
      background: var(--glass);
      -webkit-backdrop-filter: var(--frost);
      backdrop-filter: var(--frost);
      box-shadow: var(--rim);
    }
    .blocks::before {
      content: '';
      position: absolute;
      z-index: -1;
      inset: 0;
      border-radius: inherit;
    }

    .blocks {
      top: var(--edge);
      right: calc(var(--edge) + env(safe-area-inset-right));
      padding: 0.25rem;
      border-radius: 0.85rem;
      background: none;
      overflow: visible;
    }
    .blocks a {
      flex: none;
      height: 2.5rem;
      padding-inline: 0.85rem;
      border-radius: 0.65rem;
    }
    /* A look at the block under the pointer. */
    .peek {
      position: absolute;
      z-index: 1;
      top: calc(100% + 0.75rem);
      left: 50%;
      width: 13rem;
      padding: 0.45rem 0.45rem 0.7rem;
      border-radius: 1rem;
      translate: -50%;
      color: var(--ink);
      pointer-events: none;
    }
    /* The last two would reach past the screen. */
    .blocks a:nth-last-child(-n + 2) .peek {
      right: -0.25rem;
      left: auto;
      translate: none;
    }
    .blocks a:not([aria-current]):is(:hover, :focus-visible) .peek {
      display: block;
    }
    .peek img {
      width: 100%;
      aspect-ratio: 4 / 3;
      object-fit: cover;
      border-radius: 0.45rem;
    }
    .peek strong {
      display: block;
      margin: 0.6rem 0.3rem 0.15rem;
      font-size: 1.375rem;
    }
    .peek small {
      margin-inline: 0.3rem;
    }

    /* Floors top to bottom, as they stand in the building. */
    .floors {
      top: calc(50% + 0.2rem);
      right: calc(var(--edge) + env(safe-area-inset-right));
      display: grid;
      gap: 1px;
      margin: 0;
      padding: 0.25rem;
      border-radius: 0.85rem;
      translate: 0 -50%;
    }
    .floors a {
      width: 2.75rem;
      height: clamp(1.5rem, (100dvh - 13.5rem) / 12, 2.5rem);
      border-radius: 0.65rem;
      background: none;
    }
    .floors a.hot,
    .blocks a.hot {
      background: var(--glass-hot);
    }

    .map {
      top: auto;
      right: auto;
      bottom: var(--edge);
      left: calc(var(--edge) + env(safe-area-inset-left));
      width: 8.5rem;
    }
    .menus > :global(.sun) {
      bottom: var(--edge);
      left: calc(var(--edge) + 9.4rem + env(safe-area-inset-left));
      width: 27rem;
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
      top: calc(var(--edge) + 2rem);
    }
    h1 {
      font-size: 2rem;
    }
    .flat {
      width: max-content;
      margin-top: 0.6rem;
      padding: 0.6rem 1rem;
    }
    .flat .pic,
    .flat img,
    .flat small {
      display: none;
    }
    .floors {
      grid-template-columns: repeat(3, 1fr);
    }
    .floors a {
      height: 2.5rem;
    }
    .map {
      width: 5.5rem;
    }
    .menus > :global(.sun) {
      left: calc(var(--edge) + 6.2rem + env(safe-area-inset-left));
      width: 22rem;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
      transition: none !important;
    }
  }
</style>
