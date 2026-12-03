import "@testing-library/jest-dom";
import { vi } from "vitest";

vi.mock("plotly.js-dist-min", () => ({
  default: {
    newPlot: vi.fn().mockResolvedValue(undefined),
  },
}));

if (typeof window !== "undefined" && !window.URL.createObjectURL) {
  window.URL.createObjectURL = () => "blob:mock-url";
  window.URL.revokeObjectURL = () => {};
}
