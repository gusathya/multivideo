export interface GridPreset {
  cols: number;
  rows: number;
  label: string;
}

export const GRID_PRESETS: Record<string, GridPreset> = {
  "1x1": { cols: 1, rows: 1, label: "1×1" },
  "1x2": { cols: 1, rows: 2, label: "1×2" },
  "2x2": { cols: 2, rows: 2, label: "2×2" },
  "2x3": { cols: 2, rows: 3, label: "2×3" },
  "3x3": { cols: 3, rows: 3, label: "3×3" },
  "4x4": { cols: 4, rows: 4, label: "4×4" },
};

const TOOLBAR_HEIGHT_PX = 56;

export class GridLayoutEngine {
  private container: HTMLElement;
  private currentCols: number = 1;
  private currentRows: number = 1;

  constructor(container: HTMLElement) {
    if (!container) throw new Error("GridLayoutEngine requires a valid container element.");
    this.container = container;
    this.applyBaseStyles();
  }

  private applyBaseStyles(): void {
    this.container.style.display = "grid";
    this.container.style.width = "100vw";
    this.container.style.height = `calc(100vh - ${TOOLBAR_HEIGHT_PX}px)`;
    this.container.style.overflow = "hidden";
    this.container.style.boxSizing = "border-box";
  }

  setLayout(cols: number, rows: number): void {
    if (cols < 1 || rows < 1) throw new Error(`Invalid grid dimensions: ${cols}x${rows}. Both must be >= 1.`);
    if (!Number.isInteger(cols) || !Number.isInteger(rows)) throw new Error("Grid dimensions must be integers.");
    this.currentCols = cols;
    this.currentRows = rows;
    this.container.style.gridTemplateColumns = `repeat(${cols}, 1fr)`;
    this.container.style.gridTemplateRows = `repeat(${rows}, 1fr)`;
  }

  applyPreset(presetKey: string): void {
    const preset = GRID_PRESETS[presetKey];
    if (!preset) throw new Error(`Unknown preset key: "${presetKey}". Valid keys: ${Object.keys(GRID_PRESETS).join(", ")}`);
    this.setLayout(preset.cols, preset.rows);
  }

  fitToScreen(count: number): { cols: number; rows: number } {
    if (count < 1) throw new Error(`fitToScreen requires count >= 1, got ${count}.`);
    const candidates: Array<[number, number]> = [
      [1, 1], [1, 2], [2, 1], [2, 2],
      [2, 3], [3, 2], [3, 3], [3, 4],
      [4, 3], [4, 4], [4, 5], [5, 4], [5, 5],
    ];
    for (const [cols, rows] of candidates) {
      if (cols * rows >= count) {
        this.setLayout(cols, rows);
        return { cols, rows };
      }
    }
    const side = Math.ceil(Math.sqrt(count));
    this.setLayout(side, side);
    return { cols: side, rows: side };
  }

  getCurrentLayout(): { cols: number; rows: number } {
    return { cols: this.currentCols, rows: this.currentRows };
  }

  getToolbarHeight(): number {
    return TOOLBAR_HEIGHT_PX;
  }
}
