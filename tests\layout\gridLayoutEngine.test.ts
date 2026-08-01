import { describe, it, expect, beforeEach } from "vitest";
import { GridLayoutEngine, GRID_PRESETS } from "../../src/layout/gridLayoutEngine";

function makeContainer(): HTMLElement {
  const el = document.createElement("div");
  document.body.appendChild(el);
  return el;
}

describe("GridLayoutEngine", () => {
  let container: HTMLElement;
  let engine: GridLayoutEngine;

  beforeEach(() => {
    container = makeContainer();
    engine = new GridLayoutEngine(container);
  });

  it("applies base styles on construction", () => {
    expect(container.style.display).toBe("grid");
    expect(container.style.width).toBe("100vw");
    expect(container.style.height).toBe("calc(100vh - 56px)");
    expect(container.style.overflow).toBe("hidden");
  });

  it("setLayout updates grid-template-columns and grid-template-rows", () => {
    engine.setLayout(3, 2);
    expect(container.style.gridTemplateColumns).toBe("repeat(3, 1fr)");
    expect(container.style.gridTemplateRows).toBe("repeat(2, 1fr)");
    expect(engine.getCurrentLayout()).toEqual({ cols: 3, rows: 2 });
  });

  it("setLayout throws on invalid dimensions", () => {
    expect(() => engine.setLayout(0, 2)).toThrow("Invalid grid dimensions");
    expect(() => engine.setLayout(2, -1)).toThrow("Invalid grid dimensions");
    expect(() => engine.setLayout(1.5, 2)).toThrow("integers");
  });

  it("applyPreset applies all defined presets correctly", () => {
    const cases: Array<[string, number, number]> = [
      ["1x1", 1, 1], ["1x2", 1, 2], ["2x2", 2, 2],
      ["2x3", 2, 3], ["3x3", 3, 3], ["4x4", 4, 4],
    ];
    for (const [key, cols, rows] of cases) {
      engine.applyPreset(key);
      expect(engine.getCurrentLayout()).toEqual({ cols, rows });
      expect(container.style.gridTemplateColumns).toBe(`repeat(${cols}, 1fr)`);
      expect(container.style.gridTemplateRows).toBe(`repeat(${rows}, 1fr)`);
    }
  });

  it("applyPreset throws for unknown preset key", () => {
    expect(() => engine.applyPreset("5x5")).toThrow("Unknown preset key");
  });

  it("fitToScreen selects smallest grid fitting count", () => {
    expect(engine.fitToScreen(1)).toEqual({ cols: 1, rows: 1 });
    expect(engine.fitToScreen(2)).toEqual({ cols: 1, rows: 2 });
    expect(engine.fitToScreen(4)).toEqual({ cols: 2, rows: 2 });
    expect(engine.fitToScreen(5)).toEqual({ cols: 2, rows: 3 });
    expect(engine.fitToScreen(9)).toEqual({ cols: 3, rows: 3 });
    expect(engine.fitToScreen(16)).toEqual({ cols: 4, rows: 4 });
  });

  it("fitToScreen updates the container grid styles", () => {
    engine.fitToScreen(5);
    expect(container.style.gridTemplateColumns).toBe("repeat(2, 1fr)");
    expect(container.style.gridTemplateRows).toBe("repeat(3, 1fr)");
  });

  it("fitToScreen throws for count < 1", () => {
    expect(() => engine.fitToScreen(0)).toThrow("count >= 1");
    expect(() => engine.fitToScreen(-3)).toThrow("count >= 1");
  });

  it("GRID_PRESETS contains all required presets", () => {
    const required = ["1x1", "1x2", "2x2", "2x3", "3x3", "4x4"];
    for (const key of required) {
      expect(GRID_PRESETS).toHaveProperty(key);
      expect(GRID_PRESETS[key].cols).toBeGreaterThanOrEqual(1);
      expect(GRID_PRESETS[key].rows).toBeGreaterThanOrEqual(1);
    }
  });

  it("getToolbarHeight returns 56", () => {
    expect(engine.getToolbarHeight()).toBe(56);
  });
});
