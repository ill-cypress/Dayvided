// Use actual List displacement in vp. Ignore small reversals while a finger settles.
export class FeedBars {
  private travel: number = 0
  private hidden: boolean = false

  reset(): void {
    this.travel = 0
    this.hidden = false
  }

  scroll(delta: number): boolean {
    if (delta * this.travel < 0) {
      this.travel = 0
    }
    this.travel += delta
    if (this.travel >= 24) {
      this.hidden = true
    } else if (this.travel <= -12) {
      this.hidden = false
    }
    return this.hidden
  }
}
