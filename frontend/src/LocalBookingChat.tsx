import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { MessageCircle, Send, Mic, MicOff } from 'lucide-react'
import { bookingChatApi, type BookingChatMessage } from './api'
import { connectRealtime } from './realtime'

type ChatRole = 'customer' | 'provider'
type SpeechResult = { isFinal: boolean; [index: number]: { transcript: string } }
type SpeechRecognitionLike = {
  lang: string
  continuous: boolean
  interimResults: boolean
  onresult: ((event: { results: SpeechResult[] }) => void) | null
  onerror: (() => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
}
type SpeechWindow = Window & {
  SpeechRecognition?: new () => SpeechRecognitionLike
  webkitSpeechRecognition?: new () => SpeechRecognitionLike
}

function containsSensitiveData(value: string) {
  return /\b\d{12}\b|(?:\d[ -]?){13,19}|\b(?:otp|one[- ]time code)\s*[:#-]?\s*\d{4,8}\b/i.test(value)
}

export default function LocalBookingChat({ bookingId, role }: { bookingId: string; role: ChatRole }) {
  const [messages, setMessages] = useState<BookingChatMessage[]>([])
  const [draft, setDraft] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(true)
  const [sending, setSending] = useState(false)
  const [listening, setListening] = useState(false)
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)

  const refresh = useCallback(async () => {
    try {
      const result = await bookingChatApi.getMessages(bookingId)
      setMessages(result)
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Unable to load booking chat.')
    } finally {
      setLoading(false)
    }
  }, [bookingId])

  useEffect(() => {
    void refresh()
    const timer = window.setInterval(() => void refresh(), 4000)
    const disconnect = connectRealtime((event, payload) => {
      if (event === 'chat:message' && payload?.booking_id === bookingId) {
        void refresh()
      }
    })
    return () => {
      window.clearInterval(timer)
      disconnect()
    }
  }, [bookingId, refresh])

  useEffect(() => () => recognitionRef.current?.stop(), [])

  const toggleVoice = () => {
    if (listening) {
      recognitionRef.current?.stop()
      setListening(false)
      return
    }
    const speechWindow = window as SpeechWindow
    const SpeechRecognition = speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition
    if (!SpeechRecognition) {
      setNotice('Voice input is not supported in this browser. Please use Chrome.')
      return
    }
    try {
      const recognition = new SpeechRecognition()
      recognition.lang = 'en-IN'
      recognition.continuous = true
      recognition.interimResults = true
      recognition.onresult = (event) => {
        const transcript = Array.from(event.results)
          .filter((result) => result.isFinal)
          .map((result) => result[0].transcript)
          .join(' ')
        if (transcript) setDraft((previous) => previous.trim() ? `${previous.trim()} ${transcript}` : transcript)
      }
      recognition.onerror = () => {
        setListening(false)
        setNotice('Microphone recognition failed. Check microphone permission and try again.')
      }
      recognition.onend = () => setListening(false)
      recognitionRef.current = recognition
      recognition.start()
      setListening(true)
      setNotice('Listening... Speak now. You can edit the text before sending.')
    } catch {
      setListening(false)
      setNotice('Could not start microphone. Please try again.')
    }
  }

  const send = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const text = draft.trim()
    if (!text || sending) return
    if (containsSensitiveData(text)) {
      setNotice('Sensitive numbers and codes are blocked. Never share OTPs, ID numbers or card details in chat.')
      return
    }
    setSending(true)
    setNotice('')
    try {
      const saved = await bookingChatApi.sendMessage(bookingId, text.slice(0, 800))
      setMessages((current) => current.some((item) => item.id === saved.id) ? current : [...current, saved])
      setDraft('')
    } catch (error) {
      setNotice(error instanceof Error ? error.message : 'Message could not be sent. Please retry.')
    } finally {
      setSending(false)
    }
  }

  return (
    <section className="local-booking-chat" aria-label="Booking chat">
      <div className="local-chat-heading">
        <MessageCircle size={15} />
        <strong>Booking chat</strong>
        <small>Live chat</small>
      </div>
      <div className="local-chat-messages" aria-live="polite">
        {loading ? <p>Loading messages...</p> :
          messages.length === 0 ? <p>No messages yet. Send a message to your booking partner.</p> :
          messages.slice(-30).map((message) => (
            <p className={message.sender_role === role ? 'local-chat-message mine' : 'local-chat-message'} key={message.id}>
              <span>{message.sender_role === 'customer' ? 'Customer' : 'Provider'}</span>
              {message.message}
              <small>{message.created_at ? new Date(message.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''}</small>
            </p>
          ))}
      </div>
      <form onSubmit={send}>
        <input
          value={draft}
          onChange={(event) => { setDraft(event.target.value); setNotice('') }}
          maxLength={800}
          placeholder="Type or speak your message"
          aria-label="Chat message"
        />
        <button type="button" onClick={toggleVoice} className={listening ? 'voice-recording' : ''} aria-label={listening ? 'Stop voice input' : 'Start voice input'} title={listening ? 'Stop listening' : 'Speak message'}>
          {listening ? <MicOff size={16} /> : <Mic size={16} />}
        </button>
        <button type="submit" disabled={!draft.trim() || sending} aria-label="Send message">
          <Send size={15} />
        </button>
      </form>
      {notice && <small className="local-chat-notice" role="status">{notice}</small>}
      <small className="local-chat-privacy">Messages are stored securely with this booking. Never share OTPs or private ID/card details.</small>
    </section>
  )
}
