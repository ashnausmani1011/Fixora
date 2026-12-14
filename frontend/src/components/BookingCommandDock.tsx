import React from "react";
import "./FixoraExtras.css";

export interface BookingCommandDockProps {
  status: string;
  serviceName: string;
  etaMinutes?: number;
  lockedPrice?: string;
  technicianName?: string;
  technicianId?: string;
  rating?: number;
  completedJobs?: number;
  skills?: string[];
  audioCall?: React.ReactNode;
  liveMap?: React.ReactNode;
  priceLock?: React.ReactNode;
  onSOS?: () => void;
}

export function BookingCommandDock({
  status, serviceName, etaMinutes, lockedPrice,
  technicianName = "Technician assigned", technicianId,
  rating, completedJobs, skills = [],
  audioCall, liveMap, priceLock, onSOS,
}: BookingCommandDockProps) {
  return (
    <section className="fx-command-dock" aria-label="Live booking command dock">
      <div className="fx-dock-heading"><span><i /> LIVE BOOKING</span><strong>{status}</strong></div>
      <h3>{serviceName}</h3>
      <div className="fx-dock-meta">
        {etaMinutes != null && <span>◷ {etaMinutes} min ETA</span>}
        {lockedPrice && <span>🔒 {lockedPrice}</span>}
      </div>
      <div className="fx-technician">
        <div className="fx-tech-avatar">✦</div>
        <div><strong>{technicianName}</strong><small>{technicianId || "Technician ID pending"}</small></div>
        <span className="fx-verified">✓ Provider ID</span>
        <p>★ {rating ?? "—"} · {completedJobs ?? "—"} jobs completed</p>
        <div className="fx-skill-list">{skills.map(skill => <span key={skill}>{skill}</span>)}</div>
      </div>
      {priceLock}
      <div className="fx-dock-actions">
        {audioCall && <div>{audioCall}</div>}
        {liveMap && <div>{liveMap}</div>}
        {onSOS && <button type="button" className="fx-sos-button" onClick={onSOS}>🛡 SOS / Emergency</button>}
      </div>
    </section>
  );
}
