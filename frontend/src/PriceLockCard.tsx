type Quote = {
  quote_id: string;
  final_min: number;
  final_max: number;
  discount_amount: number;
  emergency_surcharge: number;
  coupon_code: string | null;
  is_emergency: boolean;
  reason: string;
  expires_at: string;
};

export function PriceLockCard({ quote }: { quote: Quote }) {
  const expiresIn = Math.max(
    0,
    Math.floor((new Date(quote.expires_at).getTime() - Date.now()) / 60000),
  );

  return (
    <div
      className={`rounded-2xl border-2 p-4 ${
        quote.is_emergency
          ? "border-amber-500 bg-amber-50"
          : "border-emerald-500 bg-emerald-50"
      }`}
    >
      <div className="flex items-center justify-between">
        <span
          className={`text-xs font-bold uppercase tracking-wide ${
            quote.is_emergency ? "text-amber-800" : "text-emerald-800"
          }`}
        >
          {quote.is_emergency ? "⚡ Emergency Booking" : "🔒 Price Locked"}
        </span>
        <span
          className={`text-xs ${
            quote.is_emergency ? "text-amber-700" : "text-emerald-700"
          }`}
        >
          {expiresIn} min valid
        </span>
      </div>

      <div
        className={`mt-2 text-3xl font-black ${
          quote.is_emergency ? "text-amber-900" : "text-emerald-900"
        }`}
      >
        ₹{quote.final_min.toFixed(0)} – ₹{quote.final_max.toFixed(0)}
      </div>

      {quote.discount_amount > 0 && (
        <div className="text-sm text-emerald-700">
          {quote.coupon_code} — saved ₹{quote.discount_amount.toFixed(0)}
        </div>
      )}

      {quote.is_emergency && (
        <div className="mt-2 rounded-lg bg-amber-200 p-2 text-xs font-medium text-amber-900">
          {quote.reason}
        </div>
      )}

      <div
        className={`mt-2 text-xs ${
          quote.is_emergency ? "text-amber-700" : "text-emerald-700"
        }`}
      >
        Isse zyada nahi lenge. Extra kaam ke liye approval zaroori.
      </div>
    </div>
  );
}