export type Report = {
  id: string; lat: number; lon: number; place_name: string; headcount: number;
  children: number; elderly: number; medical: number; shelter: "none"|"partial"|"adequate";
  status: string; source: string; confidence: number;
};
export type Depot = { id: string; name: string; lat: number; lon: number; kit_stock: number };
export type Team = { id: string; name: string; depot_id: string; capacity_kits: number; status: string };
export type Stop = { report_id: string; place_name: string; lat: number; lon: number; kits: number; arrival_minute: number; explanation: string; score: number };
export type Route = { team_id: string; team_name: string; depot_id: string; stops: Stop[]; return_minute: number };
export type Plan = { version: number; strategy: "alaav"|"nearest"; state: string; routes: Route[]; unserved_reports: {report_id:string;place_name:string;delivered:number;need:number;reason:string}[]; metrics: any; params: any };
