import { useQuery } from "@tanstack/react-query";
import { api } from "./api";

type BenchmarkResult = {
  seeds: number[];
  mean_improvement: number;
  ci95: number;
  win_rate: number;
  rows: Array<{
    seed: number;
    alaav: number;
    nearest: number;
    improvement: number;
    alaav_travel: number;
    nearest_travel: number;
    alaav_wins: boolean;
  }>;
  synthetic: boolean;
};

export function Benchmark() {
  const benchmark = useQuery({
    queryKey:["benchmark"],
    queryFn:()=>api<{result:BenchmarkResult|null;detail:string|null}>("/benchmark/latest"),
  });
  const result = benchmark.data?.result;
  return (
    <section className="content">
      <div className="panel">
        <h2>Benchmark</h2>
        {benchmark.isLoading&&<p>Loading benchmark…</p>}
        {benchmark.isError&&<p>Unable to load benchmark results.</p>}
        {!benchmark.isLoading&&!benchmark.isError&&!result&&
          <p>{benchmark.data?.detail || "No benchmark has been run yet."}</p>}
        {result&&<>
          <p>Synthetic held-out evaluation across {result.seeds.length} seeds.</p>
          <div className="stats benchmark-summary">
            <div className="stat"><small>MEAN IMPROVEMENT</small><strong>{result.mean_improvement.toFixed(2)}</strong></div>
            <div className="stat"><small>95% CI</small><strong>±{result.ci95.toFixed(2)}</strong></div>
            <div className="stat"><small>WIN RATE</small><strong>{(result.win_rate*100).toFixed(1)}%</strong></div>
          </div>
          <div className="benchmark-table">
            <table>
              <thead><tr><th>Seed</th><th>ALAAV</th><th>Nearest</th><th>Improvement</th><th>ALAAV travel</th><th>Nearest travel</th><th>Result</th></tr></thead>
              <tbody>{result.rows.map(row=>(
                <tr key={row.seed}>
                  <td>{row.seed}</td><td>{row.alaav.toFixed(2)}</td><td>{row.nearest.toFixed(2)}</td>
                  <td>{row.improvement.toFixed(2)}</td><td>{row.alaav_travel.toFixed(1)}</td>
                  <td>{row.nearest_travel.toFixed(1)}</td><td>{row.alaav_wins?"ALAAV":"Nearest"}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </>}
      </div>
    </section>
  );
}
