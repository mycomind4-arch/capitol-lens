/** Map the transaction labels used by House PTR disclosures to safe UI labels.
 * Never treat an unrecognized value as a sale: that creates false signals.
 */
export function getTransactionDisplay(value) {
  const raw = String(value ?? '').trim()
  const normalized = raw.toLowerCase().replace(/[\s_-]+/g, ' ')

  if (/^(p|purchase|purchased|buy|bought)$/.test(normalized) || normalized.includes('purchase')) {
    return { label: 'BUY', side: 'buy', className: 'trade-buy' }
  }
  if (/^(s|partial sale|sale|sell|sold)$/.test(normalized) || normalized.includes('sale') || normalized.includes('sell')) {
    return { label: normalized.includes('partial') ? 'PARTIAL SALE' : 'SELL', side: 'sell', className: 'trade-sale' }
  }
  if (normalized === 'exchange' || normalized.includes('exchange')) {
    return { label: 'EXCHANGE', side: 'neutral', className: 'trade-neutral' }
  }
  return { label: raw ? raw.toUpperCase() : 'UNKNOWN', side: 'neutral', className: 'trade-neutral' }
}
