/// <reference types="vite/client" />

declare module "plotly.js-dist-min" {
  const Plotly: {
    newPlot: (
      root: HTMLElement,
      data: Record<string, unknown>[],
      layout?: Record<string, unknown>,
      config?: Record<string, unknown>
    ) => Promise<unknown>;
  };
  export default Plotly;
}
