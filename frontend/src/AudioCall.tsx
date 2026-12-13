import { useCallback, useEffect, useRef, useState } from 'react'
import { io, type Socket } from 'socket.io-client'
import { Mic, MicOff, Phone, PhoneCall, PhoneOff, Volume2 } from 'lucide-react'

interface AudioCallProps {
  bookingId: string
  remoteUserId: string
  remoteName: string
}

type CallPhase = 'idle' | 'calling' | 'incoming' | 'connecting' | 'connected'

const socketUrl = import.meta.env.DEV
  ? undefined
  : import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || undefined

export default function AudioCall({
  bookingId,
  remoteUserId,
  remoteName,
}: AudioCallProps) {
  const [phase, setPhase] = useState<CallPhase>('idle')
  const [incomingName, setIncomingName] = useState('')
  const [muted, setMuted] = useState(false)
  const [speaker, setSpeaker] = useState(true)
  const [seconds, setSeconds] = useState(0)
  const socketRef = useRef<Socket | null>(null)
  const peerRef = useRef<RTCPeerConnection | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const remoteAudioRef = useRef<HTMLAudioElement | null>(null)
  const activeRemoteId = useRef(remoteUserId)
  const pendingIce = useRef<RTCIceCandidateInit[]>([])

  const stopMedia = useCallback(() => {
    peerRef.current?.close()
    peerRef.current = null
    streamRef.current?.getTracks().forEach((track) => track.stop())
    streamRef.current = null
    pendingIce.current = []
    if (remoteAudioRef.current) remoteAudioRef.current.srcObject = null
    setPhase('idle')
    setMuted(false)
    setSeconds(0)
  }, [])

  const ensureMedia = useCallback(async () => {
    if (!navigator.mediaDevices?.getUserMedia) {
      throw new Error('Microphone calling requires HTTPS or localhost and browser microphone support.')
    }
    if (!streamRef.current) {
      streamRef.current = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
        video: false,
      })
    }
    return streamRef.current
  }, [])

  const ensurePeer = useCallback(async () => {
    if (peerRef.current) return peerRef.current
    const stream = await ensureMedia()
    const peer = new RTCPeerConnection({
      iceServers: [{ urls: 'stun:stun.l.google.com:19302' }],
    })
    stream.getTracks().forEach((track) => peer.addTrack(track, stream))
    peer.ontrack = (event) => {
      if (remoteAudioRef.current) {
        remoteAudioRef.current.srcObject = event.streams[0]
        void remoteAudioRef.current.play().catch(() => undefined)
      }
    }
    peer.onicecandidate = (event) => {
      if (event.candidate) {
        socketRef.current?.emit('call:ice', {
          booking_id: bookingId,
          to_user_id: activeRemoteId.current,
          candidate: event.candidate.toJSON(),
        })
      }
    }
    peer.onconnectionstatechange = () => {
      if (peer.connectionState === 'connected') setPhase('connected')
      if (['failed', 'disconnected', 'closed'].includes(peer.connectionState)) {
        if (peer.connectionState !== 'disconnected') stopMedia()
      }
    }
    peerRef.current = peer
    return peer
  }, [bookingId, ensureMedia, stopMedia])

  const flushIce = useCallback(async (peer: RTCPeerConnection) => {
    const candidates = pendingIce.current.splice(0)
    for (const candidate of candidates) {
      try { await peer.addIceCandidate(candidate) } catch { /* stale candidate */ }
    }
  }, [])

  useEffect(() => {
    const token = sessionStorage.getItem('fixora_access_token')
    if (!token) return
    const socket = io(socketUrl, {
      path: '/socket.io',
      auth: { token },
      transports: ['websocket', 'polling'],
    })
    socketRef.current = socket

    socket.on('call:incoming', (payload: { booking_id: string; from_user_id: string; from_name: string }) => {
      if (payload.booking_id !== bookingId) return
      activeRemoteId.current = payload.from_user_id
      setIncomingName(payload.from_name || remoteName)
      setPhase('incoming')
    })
    socket.on('call:accepted', async (payload: { booking_id: string; from_user_id: string }) => {
      if (payload.booking_id !== bookingId) return
      activeRemoteId.current = payload.from_user_id
      try {
        const peer = await ensurePeer()
        const offer = await peer.createOffer()
        await peer.setLocalDescription(offer)
        socket.emit('call:offer', {
          booking_id: bookingId,
          to_user_id: activeRemoteId.current,
          description: peer.localDescription,
        })
        setPhase('connecting')
      } catch {
        stopMedia()
      }
    })
    socket.on('call:offer', async (payload: { booking_id: string; from_user_id: string; description: RTCSessionDescriptionInit }) => {
      if (payload.booking_id !== bookingId) return
      activeRemoteId.current = payload.from_user_id
      try {
        const peer = await ensurePeer()
        await peer.setRemoteDescription(payload.description)
        await flushIce(peer)
        const answer = await peer.createAnswer()
        await peer.setLocalDescription(answer)
        socket.emit('call:answer', {
          booking_id: bookingId,
          to_user_id: activeRemoteId.current,
          description: peer.localDescription,
        })
        setPhase('connecting')
      } catch {
        stopMedia()
      }
    })
    socket.on('call:answer', async (payload: { booking_id: string; from_user_id: string; description: RTCSessionDescriptionInit }) => {
      if (payload.booking_id !== bookingId || !peerRef.current) return
      try {
        await peerRef.current.setRemoteDescription(payload.description)
        await flushIce(peerRef.current)
        setPhase('connecting')
      } catch {
        stopMedia()
      }
    })
    socket.on('call:ice', async (payload: { booking_id: string; candidate: RTCIceCandidateInit }) => {
      if (payload.booking_id !== bookingId || !payload.candidate) return
      if (peerRef.current?.remoteDescription) {
        try { await peerRef.current.addIceCandidate(payload.candidate) } catch { /* ignore stale ICE */ }
      } else {
        pendingIce.current.push(payload.candidate)
      }
    })
    socket.on('call:rejected', (payload: { booking_id: string }) => {
      if (payload.booking_id === bookingId) stopMedia()
    })
    socket.on('call:ended', (payload: { booking_id: string }) => {
      if (payload.booking_id === bookingId) stopMedia()
    })

    return () => {
      socket.disconnect()
      socketRef.current = null
      stopMedia()
    }
  }, [bookingId, ensurePeer, flushIce, remoteName, stopMedia])

  useEffect(() => {
    if (phase !== 'connected') return
    const timer = window.setInterval(() => setSeconds((value) => value + 1), 1000)
    return () => window.clearInterval(timer)
  }, [phase])

  const startCall = async () => {
    try {
      await ensureMedia()
      activeRemoteId.current = remoteUserId
      setPhase('calling')
      socketRef.current?.emit('call:invite', {
        booking_id: bookingId,
        to_user_id: remoteUserId,
      })
    } catch (error) {
      window.alert(error instanceof Error ? error.message : 'Microphone permission is required.')
    }
  }

  const acceptCall = async () => {
    try {
      await ensureMedia()
      setPhase('connecting')
      socketRef.current?.emit('call:accept', {
        booking_id: bookingId,
        to_user_id: activeRemoteId.current,
      })
    } catch (error) {
      window.alert(error instanceof Error ? error.message : 'Microphone permission is required.')
      socketRef.current?.emit('call:reject', {
        booking_id: bookingId,
        to_user_id: activeRemoteId.current,
      })
      stopMedia()
    }
  }

  const rejectCall = () => {
    socketRef.current?.emit('call:reject', {
      booking_id: bookingId,
      to_user_id: activeRemoteId.current,
    })
    stopMedia()
  }

  const endCall = () => {
    socketRef.current?.emit('call:end', {
      booking_id: bookingId,
      to_user_id: activeRemoteId.current,
    })
    stopMedia()
  }

  const toggleMute = () => {
    const next = !muted
    streamRef.current?.getAudioTracks().forEach((track) => { track.enabled = !next })
    setMuted(next)
  }

  const formatDuration = (value: number) =>
    `${Math.floor(value / 60).toString().padStart(2, '0')}:${(value % 60).toString().padStart(2, '0')}`

  return (
    <div className="fixora-audio-call">
      <audio ref={remoteAudioRef} autoPlay playsInline />
      {phase === 'idle' && (
        <button type="button" className="secondary-button" onClick={() => void startCall()}>
          <Phone size={15} /> Call {remoteName}
        </button>
      )}
      {phase === 'incoming' && (
        <div className="fixora-call-panel" role="dialog" aria-label="Incoming Fixora call">
          <strong><PhoneCall size={16} /> Incoming call from {incomingName}</strong>
          <div className="fixora-call-actions">
            <button type="button" className="provider-decline" onClick={rejectCall}><PhoneOff size={15} /> Decline</button>
            <button type="button" className="primary-button" onClick={() => void acceptCall()}><Phone size={15} /> Answer</button>
          </div>
        </div>
      )}
      {['calling', 'connecting', 'connected'].includes(phase) && (
        <div className="fixora-call-panel" role="status">
          <strong>{phase === 'connected' ? `Connected · ${formatDuration(seconds)}` : `Calling ${remoteName}…`}</strong>
          <div className="fixora-call-actions">
            <button type="button" className="secondary-button" onClick={toggleMute}>
              {muted ? <MicOff size={15} /> : <Mic size={15} />}{muted ? 'Unmute' : 'Mute'}
            </button>
            <button type="button" className="secondary-button" onClick={() => {
              setSpeaker((value) => {
                const next = !value
                if (remoteAudioRef.current) remoteAudioRef.current.volume = next ? 1 : 0.35
                return next
              })
            }}><Volume2 size={15} /> {speaker ? 'Speaker' : 'Earpiece'}</button>
            <button type="button" className="provider-decline" onClick={endCall}><PhoneOff size={15} /> End call</button>
          </div>
        </div>
      )}
    </div>
  )
}
