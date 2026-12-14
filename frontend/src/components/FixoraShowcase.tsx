import React, { useRef, useState } from "react";
import "./FixoraExtras.css";

export interface FixoraService {
  id: string;
  name: string;
  image: string;
  eta?: string;
  price?: string;
}

const faults = [
  { name: "AC Fault", image: "/images/faults/ac-fault.jpg", diagnosis: "Possible cooling or compressor issue", time: "1–2 hours" },
  { name: "Plumbing", image: "/images/faults/plumbing-fault.jpg", diagnosis: "Possible pipe leakage or blockage", time: "45–90 min" },
  { name: "Electrical", image: "/images/faults/electrical-fault.jpg", diagnosis: "Possible wiring or connection fault", time: "1 hour" },
  { name: "Appliance Repair", image: "/images/faults/appliance-fault.jpg", diagnosis: "Appliance inspection required", time: "1–2 hours" },
  { name: "Termite Damage", image: "/images/faults/termite-damage.jpg", diagnosis: "Possible termite activity", time: "Inspection required" },
  { name: "Wall Painting", image: "/images/faults/wall-paint-damage.jpg", diagnosis: "Surface preparation may be needed", time: "2–4 hours" },
];

interface FixoraShowcaseProps {
  services?: FixoraService[];
  onChoosePhoto?: (file: File) => void;
  onAnalyzePhoto?: (file: File) => void;
  onBookService?: (serviceName: string) => void;
  onSelectService?: (service: FixoraService) => void;
}

export function FixoraShowcase({
  services = [],
  onChoosePhoto,
  onAnalyzePhoto,
  onBookService,
  onSelectService,
}: FixoraShowcaseProps) {
  const [selected, setSelected] = useState(0);
  const [photo, setPhoto] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const picker = useRef<HTMLInputElement>(null);
  const fault = faults[selected];

  const choose = (file?: File) => {
    if (!file) return;
    setPhoto(file);
    setPreview(URL.createObjectURL(file));
    onChoosePhoto?.(file);
  };

  return (
    <section className="fx-showcase">
      <div className="fx-showcase-heading">
        <div><span className="fx-eyebrow">FIXORA • SMART HOME SERVICES</span>
          <h2>Your home, <span>in expert hands.</span></h2>
          <p>Show us the problem. Let our service experts take it from here.</p>
        </div>
        <span className="fx-dispatch"><i /> Live dispatch</span>
      </div>

      <div className="fx-showcase-grid">
        <article className="fx-triage">
          <div className="fx-triage-top"><span>✦ AI FAULT TRIAGE</span><span>PHOTO FIRST</span></div>
          <div className="fx-fault-tabs">
            {faults.map((item, i) => <button key={item.name}
              className={selected === i ? "selected" : ""}
              onClick={() => { setSelected(i); setPhoto(null); setPreview(""); }}
              type="button">{item.name}</button>)}
          </div>
          <div className="fx-fault-image">
            <img src={preview || fault.image} alt={fault.name} />
            <span className="fx-image-tag">AI SAMPLE PREVIEW</span>
          </div>
          <h3>{fault.name}</h3>
          <p>{fault.diagnosis}</p>
          <div className="fx-triage-meta"><span>◷ {fault.time}</span><span>Price confirmed during booking</span></div>
          <input ref={picker} hidden type="file" accept="image/*"
            aria-label="Choose fault photo" onChange={e => choose(e.target.files?.[0])} />
          <div className="fx-triage-actions">
            <button type="button" onClick={() => picker.current?.click()}>Choose Photo</button>
            <button type="button" onClick={() => photo && onAnalyzePhoto?.(photo)} disabled={!photo}>Analyze Photo</button>
          </div>
          <button className="fx-book-main" type="button" onClick={() => onBookService?.(fault.name)}>Continue to Booking →</button>
        </article>

        <div className="fx-service-area">
          <div className="fx-service-heading"><div><span className="fx-eyebrow">EXPLORE FIXORA</span><h3>Services for every need</h3></div></div>
          <div className="fx-service-grid">
            {services.map(service => <button type="button" key={service.id}
              className="fx-service-card" onClick={() => { onSelectService?.(service); onBookService?.(service.name); }}>
              <img src={service.image} alt="" />
              <strong>{service.name}</strong>
              <span>{service.eta || "Check availability"}</span>
              <small>{service.price || "View pricing"} →</small>
            </button>)}
            {!services.length && <p className="fx-empty-services">Connect your existing service catalogue using the services prop.</p>}
          </div>
        </div>
      </div>
    </section>
  );
}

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
        <span className="fx-verified">✓ Verified</span>
        <p>★ {rating ?? "—"} · {completedJobs ?? "—"} jobs completed</p>
        <div className="fx-skill-list">{skills.map(skill => <span key={skill}>{skill}</span>)}</div>
      </div>
      {priceLock}
      <div className="fx-dock-actions">
        {audioCall && <div>{audioCall}</div>}
        {liveMap && <div>{liveMap}</div>}
        <button type="button" className="fx-sos-button" onClick={onSOS} disabled={!onSOS}>SOS</button>
      </div>
    </section>
  );
}
