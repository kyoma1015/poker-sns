/** Display projection AFTER existing certificate/content/query validation.
 * Missing action EV is nullable; no interpolation, CF substitution or promotion.
 */
import { findIntegrityCheckedRange } from './rangeIntegrity.ts'
import { handLabels, positions } from './rangeCatalog.ts'
import type { ReviewedCertificate, VerifiedRange } from './rangeCatalog.ts'
export type DisplayEV = { valueBb: number; intervalBb: [number, number] } | null
export type ReleaseDisplay = {
  range: VerifiedRange;
  profile: { position: string; stage: string; stackBb: string; format: string; anteBb: string; rakePct: string };
  hands: Record<string, { frequencies: number[]; ev: DisplayEV; actions: { label: string; frequency: number; ev: DisplayEV }[] }>;
}
export async function searchReleaseDisplay(query: unknown, catalog: readonly unknown[],
  certificates: Readonly<Record<string, ReviewedCertificate>>): Promise<ReleaseDisplay | null> {
  const range = await findIntegrityCheckedRange(query, catalog, certificates)
  if (!range) return null
  const hands: ReleaseDisplay['hands'] = {}
  for (const label of handLabels) {
    const row = range.hands[label]
    hands[label] = { frequencies: [...row.frequencies], ev: { valueBb: row.evBb, intervalBb: [...row.evIntervalBb] as [number, number] },
      actions: range.actions.map((action, i) => ({ label: action, frequency: row.frequencies[i],
        ev: row.actionEvBb && row.actionEvIntervalBb ? { valueBb: row.actionEvBb[i], intervalBb: [...row.actionEvIntervalBb[i]] as [number, number] } : null })) }
  }
  return { range, hands, profile: { position: positions(range.query.players).find(p => p.seat === range.query.seat)!.label,
    stage: range.query.stage, stackBb: range.query.stackBb, format: range.query.format, anteBb: range.query.anteBb, rakePct: range.query.rakePct } }
}
export function displayEV(value: DisplayEV): string {
  return value === null ? '未提供（0 BBではありません）' : `${value.valueBb.toFixed(3)} BB、区間 [${value.intervalBb.map(x => x.toFixed(3)).join(', ')}] BB`
}
