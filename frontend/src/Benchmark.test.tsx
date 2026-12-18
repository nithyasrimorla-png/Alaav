import { renderToStaticMarkup } from "react-dom/server";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it } from "vitest";
import { Benchmark } from "./Benchmark";

describe("Benchmark", () => {
  it("renders persisted benchmark metrics and rows", () => {
    const queryClient = new QueryClient();
    queryClient.setQueryData(["benchmark"], {
      result: {
        seeds: [0, 1],
        mean_improvement: 2172.79,
        ci95: 372.97,
        win_rate: 1,
        rows: [{
          seed: 0,
          alaav: 5000,
          nearest: 3000,
          improvement: 2000,
          alaav_travel: 120,
          nearest_travel: 150,
          alaav_wins: true,
        }],
        synthetic: true,
      },
      detail: null,
    });

    const markup = renderToStaticMarkup(
      <QueryClientProvider client={queryClient}>
        <Benchmark />
      </QueryClientProvider>,
    );

    expect(markup).toContain("2172.79");
    expect(markup).toContain("±372.97");
    expect(markup).toContain("100.0%");
    expect(markup).toContain("2000.00");
    expect(markup).toContain("ALAAV");
  });
});
