import { indiaTime, momentAt, sunTimes } from './day';

/** The time a page shows: the clock in India, until someone picks another on the time bar. */
export class Daylight {
  clock = $state(12);
  /** The time picked on the bar; null while the bar follows the clock. */
  picked = $state<number | null>(null);
  sun = $state<[number, number]>([6, 18]);
  time = $derived(this.picked ?? this.clock);
  moment = $derived(momentAt(this.time, this.sun));

  /** Follows the clock until the returned function is called. */
  start() {
    const tell = () => {
      this.sun = sunTimes();
      this.clock = indiaTime();
    };
    tell();
    const ticking = setInterval(tell, 20000);
    return () => clearInterval(ticking);
  }
}
