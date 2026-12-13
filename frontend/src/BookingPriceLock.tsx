import { useEffect, useState } from 'react';
import { pricingApi, type PriceQuoteResponse, type CouponListItem } from './api';

export default function BookingPriceLock({ taskId }: { taskId: string }) {
  const [quote, setQuote] = useState<PriceQuoteResponse | null>(null);
  const [coupons, setCoupons] = useState<CouponListItem[]>([]);
  const [selectedCoupon, setSelectedCoupon] = useState('');
  const [isEmergency, setIsEmergency] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const fetchQuote = async (coupon: string, emergency: boolean) => {
    setLoading(true);
    setError('');
    try {
      const q = await pricingApi.createQuote(taskId, coupon || null, emergency);
      setQuote(q);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unable to lock price.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void fetchQuote('', false);
    pricingApi.listCoupons().then(setCoupons).catch(() => undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [taskId]);

  const handleEmergencyToggle = () => {
    const next = !isEmergency;
    setIsEmergency(next);
    void fetchQuote(next ? '' : selectedCoupon, next);
  };

  const handleCouponChange = (code: string) => {
    setSelectedCoupon(code);
    void fetchQuote(code, isEmergency);
  };

  if (loading && !quote) {
    return <div className="booking-cost-estimate">🔒 Locking your price…</div>;
  }

  if (!quote) {
    return error ? <div className="assistant-error">{error}</div> : null;
  }

  return (
    <div style={{ marginTop: 16 }}>
      <div className="booking-cost-estimate" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span>⚡ Mark as emergency</span>
        <label style={{ display: 'flex', alignItems: 'center', gap: 8, cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={isEmergency}
            onChange={handleEmergencyToggle}
          />
          <span style={{ fontSize: 12 }}>Urgent help</span>
        </label>
      </div>

      {!isEmergency && (
        <div className="booking-cost-estimate" style={{ marginTop: 8 }}>
          <span>🎟️ Apply coupon</span>
          <select
            value={selectedCoupon}
            onChange={(e) => handleCouponChange(e.target.value)}
            style={{ minWidth: 180 }}
          >
            <option value="">No coupon</option>
            {coupons.map((c) => (
              <option key={c.code} value={c.code}>
                {c.code} — {c.description}
              </option>
            ))}
          </select>
        </div>
      )}

      <div
        style={{
          marginTop: 12,
          borderRadius: 16,
          border: `2px solid ${quote.is_emergency ? '#f59e0b' : '#10b981'}`,
          background: quote.is_emergency ? '#fffbeb' : '#ecfdf5',
          padding: 16,
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ fontSize: 11, fontWeight: 700, letterSpacing: 1, color: quote.is_emergency ? '#b45309' : '#047857', textTransform: 'uppercase' }}>
            {quote.is_emergency ? '⚡ Emergency Booking' : '🔒 Price Locked'}
          </span>
          <span style={{ fontSize: 11, color: quote.is_emergency ? '#b45309' : '#047857' }}>
            {Math.max(0, Math.floor((new Date(quote.expires_at).getTime() - Date.now()) / 60000))} min valid
          </span>
        </div>
        <div style={{ fontSize: 34, fontWeight: 900, marginTop: 6, color: quote.is_emergency ? '#78350f' : '#064e3b' }}>
          ₹{quote.final_min.toFixed(0)} – ₹{quote.final_max.toFixed(0)}
        </div>
        {quote.discount_amount > 0 && (
          <div style={{ fontSize: 13, fontWeight: 600, color: '#047857', marginTop: 4 }}>
            🎉 {quote.coupon_code} — saved ₹{quote.discount_amount.toFixed(0)}
          </div>
        )}
        {quote.is_emergency && (
          <div style={{ marginTop: 8, padding: 8, background: '#fde68a', borderRadius: 8, fontSize: 12, color: '#78350f', fontWeight: 500 }}>
            {quote.reason}
          </div>
        )}
        <div style={{ marginTop: 8, fontSize: 11, color: quote.is_emergency ? '#b45309' : '#047857' }}>
          ✓ Isse zyada nahi lenge · ✓ Extra kaam ke liye approval zaroori
        </div>
      </div>
    </div>
  );
}