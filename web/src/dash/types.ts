// Mirrors docs/contracts.md "Dashboard JSON".
export interface Pin { pincode: string; lat: number; lon: number; p_model: number; p_final: number; shift: number; farmers: number; called: number; answers_yes: number; answers_no: number }
export interface Totals { farmers: number; called_tonight: number; feedback_asked: number; answered: number; yes: number; no: number }
export interface NightPin { pincode: string; p_model: number; p_final: number; shift: number; called: number; answers_yes: number; answers_no: number }
export interface HistoryRow { night: string; pins?: NightPin[]; source?: 'replay' | 'live'; p_final_mean: number; called: number; answered: number; yes: number; no: number }
export interface ReliabilityBin { bin: string; p_mean: number; reported_yes_rate: number; n: number }
export interface RecentAnswer { time: string; pincode: string; answer: 'yes' | 'no'; was_called: boolean; simulated: boolean }
export interface DashboardData {
  generated_at: string; night: string; district: string; simulated: boolean; model_version: string; mode?: 'live' | 'replay'; replay_of?: { from: string; to: string } | null
  totals: Totals; pins: Pin[]; history: HistoryRow[]; reliability: ReliabilityBin[]; recent_answers: RecentAnswer[]
}
