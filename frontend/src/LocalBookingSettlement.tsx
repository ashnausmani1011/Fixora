
import { useState } from 'react'
import { CheckCircle2, ReceiptText, Star, Printer } from 'lucide-react'
import type { CostEstimate } from './api'

type PaymentMethod = 'UPI' | 'Card demo' | 'Cash'

type Receipt = {
  bookingId: string
  receiptId: string
  amount: number
  method: PaymentMethod
  paidAt: string
  discount?: number
  gstRate?: number
  gstAmount?: number
  total?: number
}

type Review = {
  bookingId: string
  stars: number
  note: string
  submittedAt: string
}

const GST_RATE = 18 // Demo assumption; change when applicable rate is verified.

function readRecords<T>(key: string): T[] {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(key) ?? '[]')
    return Array.isArray(value) ? value as T[] : []
  } catch {
    return []
  }
}

function rupees(value: number) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }).format(value)
}

export default function LocalBookingSettlement({
  bookingId,
  cost,
}: {
  bookingId: string
  cost: CostEstimate
}) {
  const [receipt, setReceipt] = useState(
    () => readRecords<Receipt>('fixora-demo-receipts')
      .find((item) => item.bookingId === bookingId) ?? null,
  )
  const [review, setReview] = useState(
    () => readRecords<Review>('fixora-demo-reviews')
      .find((item) => item.bookingId === bookingId) ?? null,
  )
  const [stars, setStars] = useState(5)
  const [note, setNote] = useState('')
  const [method, setMethod] = useState<PaymentMethod>('UPI')
  const [discount, setDiscount] = useState('0')
  const [notice, setNotice] = useState('')

  const amount = cost.actual_total
  const discountValue = Math.min(
    amount ?? 0,
    Math.max(0, Number(discount) || 0),
  )
  const taxableAmount = Math.max(0, (amount ?? 0) - discountValue)
  const gstAmount = taxableAmount * GST_RATE / 100
  const total = taxableAmount + gstAmount

  const settle = () => {
    if (amount == null || !Number.isFinite(amount) || amount < 0) return

    const next: Receipt = {
      bookingId,
      receiptId: `FX-${Date.now().toString(36).toUpperCase()}`,
      amount,
      method,
      paidAt: new Date().toISOString(),
      discount: discountValue,
      gstRate: GST_RATE,
      gstAmount,
      total,
    }

    try {
      const records = readRecords<Receipt>('fixora-demo-receipts')
        .filter((item) => item.bookingId !== bookingId)

      localStorage.setItem(
        'fixora-demo-receipts',
        JSON.stringify([...records, next]),
      )
      setReceipt(next)
      setNotice('Demo receipt created. No real payment was charged or transferred.')
    } catch {
      setNotice('Could not save receipt. Check browser storage settings.')
    }
  }

  const submitReview = () => {
    const next: Review = {
      bookingId,
      stars,
      note: note.trim().slice(0, 500),
      submittedAt: new Date().toISOString(),
    }

    try {
      const records = readRecords<Review>('fixora-demo-reviews')
        .filter((item) => item.bookingId !== bookingId)

      localStorage.setItem(
        'fixora-demo-reviews',
        JSON.stringify([...records, next]),
      )
      setReview(next)
      setNotice('Demo review saved in this browser.')
    } catch {
      setNotice('Could not save review. Check browser storage settings.')
    }
  }

  const printReceipt = (event: React.MouseEvent<HTMLButtonElement>) => {
  const card = event.currentTarget.closest('.settlement-card') as HTMLElement | null
  if (!card) return

  card.classList.add('print-target')
  document.body.classList.add('printing-one-receipt')

  const cleanup = () => {
    card.classList.remove('print-target')
    document.body.classList.remove('printing-one-receipt')
    window.removeEventListener('afterprint', cleanup)
  }

  window.addEventListener('afterprint', cleanup)
  window.print()
}

  return (
    <article className="settlement-card">
      <div className="settlement-heading">
        <div>
          <span className="marketplace-eyebrow">
            BOOKING {bookingId.slice(0, 8)}
          </span>
          <h3>Work marked done</h3>
        </div>
        <CheckCircle2 size={19} />
      </div>

      {!receipt ? (
        <>
          <div className="settlement-cost">
            <span>Provider's final service charge</span>
            <strong>
              {amount == null ? 'Waiting for final quote' : rupees(amount)}
            </strong>
          </div>

          {amount != null && (
            <>
              <label className="settlement-method">
                Coupon discount (₹)
                <input
                  type="number"
                  min="0"
                  max={amount}
                  value={discount}
                  onChange={(event) => setDiscount(event.target.value)}
                />
              </label>

              <div className="invoice-preview">
                <h4>Invoice preview</h4>
                <p>Service charge <strong>{rupees(amount)}</strong></p>
                <p>Discount <strong>- {rupees(discountValue)}</strong></p>
                <p>GST ({GST_RATE}%) <strong>{rupees(gstAmount)}</strong></p>
                <hr />
                <p className="invoice-total">
                  Total <strong>{rupees(total)}</strong>
                </p>
              </div>

              <label className="settlement-method">
                Demo payment method
                <select
                  value={method}
                  onChange={(event) =>
                    setMethod(event.target.value as PaymentMethod)
                  }
                >
                  <option value="UPI">UPI</option>
                  <option value="Card demo">Card</option>
                  <option value="Cash">Cash</option>
                </select>
              </label>

              <button
                className="primary-button"
                type="button"
                onClick={settle}
              >
                Mark paid & create demo receipt
              </button>
            </>
          )}
        </>
      ) : (
        <details className="receipt-details">
          <summary className="receipt-summary">
            <div className="receipt-summary-main">
              <div className="receipt-summary-info">
                <strong>FIXORA · PAYMENT RECEIPT</strong>
                <span>Booking #{bookingId.slice(0, 8)} · {new Date(receipt.paidAt).toLocaleDateString('en-IN')} · {receipt.method}</span>
              </div>
              <strong className="receipt-summary-total">
                {rupees(receipt.total ?? receipt.amount)}
              </strong>
            </div>
            <span className="receipt-summary-toggle">View full receipt</span>
          </summary>
        <div className="demo-receipt invoice-print">
          <div className="invoice-header">
            <ReceiptText size={24} />
            <div>
              <h3>FIXORA</h3>
              <strong>PAYMENT RECEIPT</strong>
              <small>DEMO – NOT A TAX INVOICE</small>
            </div>
          </div>

          <hr />
          <p>Receipt ID <strong>{receipt.receiptId}</strong></p>
          <p>Booking ID <strong>{bookingId}</strong></p>
          <p>Date <strong>{new Date(receipt.paidAt).toLocaleString('en-IN')}</strong></p>
          <hr />

          <h4>Price breakdown</h4>
          <p>Service charge <strong>{rupees(receipt.amount)}</strong></p>
          <p>
            Discount
            <strong>- {rupees(receipt.discount ?? 0)}</strong>
          </p>
          <p>
            GST ({receipt.gstRate ?? GST_RATE}%)
            <strong>{rupees(receipt.gstAmount ?? 0)}</strong>
          </p>
          <hr />
          <p className="invoice-total">
            Total <strong>{rupees(receipt.total ?? receipt.amount)}</strong>
          </p>
          <p>Payment method <strong>{receipt.method}</strong></p>
          <p className="settlement-disclaimer">
            Demo transaction only. No actual money was transferred.
          </p>

          <button
            className="secondary-button no-print"
            type="button"
            onClick={printReceipt}
          >
            <Printer size={16} /> Print / Save as PDF
          </button>
        </div>
        </details>
      )}

      {!receipt && (
        <small className="settlement-disclaimer">
          Local demo only. No real payment gateway or money transfer is connected.
        </small>
      )}

      {receipt && (
        <div className="settlement-review">
          <strong>{review ? 'Your review' : 'Rate this service'}</strong>

          {review ? (
            <p>
              {'★'.repeat(review.stars)}
              {'☆'.repeat(5 - review.stars)} {review.note || 'No written note.'}
            </p>
          ) : (
            <>
              <div className="settlement-stars" role="group" aria-label="Choose a rating">
                {[1, 2, 3, 4, 5].map((value) => (
                  <button
                    key={value}
                    type="button"
                    aria-label={`${value} stars`}
                    aria-pressed={stars === value}
                    onClick={() => setStars(value)}
                  >
                    <Star
                      size={19}
                      fill={value <= stars ? 'currentColor' : 'none'}
                    />
                  </button>
                ))}
              </div>

              <textarea
                value={note}
                onChange={(event) => setNote(event.target.value)}
                maxLength={500}
                placeholder="What went well? (optional)"
              />

              <button
                className="secondary-button"
                type="button"
                onClick={submitReview}
              >
                Save demo review
              </button>
            </>
          )}
        </div>
      )}

      {notice && (
        <small className="settlement-notice" role="status">
          {notice}
        </small>
      )}
    </article>
  )
}
