import { useRef, useState } from "react";
import "./FixoraExtras.css";

export interface FixoraService {
  id: string;
  name: string;
  serviceTitle?: string;
  image: string;
  eta?: string;
  price?: string;
}

const faults = [
  { name: "AC Fault", service: "AC Service", image: "/images/faults/ac-fault.jpg", diagnosis: "Possible cooling or compressor issue", time: "1–2 hours" },
  { name: "Plumbing", service: "Plumber", image: "/images/faults/plumbing-fault.jpg", diagnosis: "Possible pipe leakage or blockage", time: "45–90 min" },
  { name: "Electrical", service: "Electrician", image: "/images/faults/electrical-fault.jpg", diagnosis: "Possible wiring or connection fault", time: "About 1 hour" },
  { name: "Appliance Repair", service: "Appliance Repair", image: "/images/faults/appliance-fault.jpg", diagnosis: "Appliance inspection required", time: "1–2 hours" },
  { name: "Termite Damage", service: "Pest Control", image: "/images/faults/termite-damage.jpg", diagnosis: "Possible termite activity", time: "Inspection required" },
  { name: "Wall Painting", service: "Painter", image: "/images/faults/wall-paint-damage.jpg", diagnosis: "Surface preparation may be needed", time: "2–4 hours" },
  { name: "Cleaning", service: "Deep Cleaning", image: "/images/faults/cleaning-problem.jpg", diagnosis: "Deep-cleaning treatment may be suitable", time: "2–4 hours" },
  { name: "Furniture Damage", service: "Carpenter", image: "/images/faults/furniture-damage.jpg", diagnosis: "Joinery or hardware repair may be needed", time: "1–3 hours" },
  { name: "Vehicle Tyre", service: "Tyre Repair", image: "/images/faults/vehicle-tire-damage.jpg", diagnosis: "Tyre inspection and puncture check advised", time: "30–60 min" },
];

interface FixoraShowcaseProps {
  services?: FixoraService[];
  onChoosePhoto?: (file: File) => void;
  onAnalyzePhoto?: (file: File) => void;
  onBookService?: (serviceName: string) => void;
  onUseSamplePhoto?: (serviceName: string) => void;
  onSelectService?: (service: FixoraService) => void;
}

export function FixoraShowcase({
  services = [],
  onChoosePhoto,
  onAnalyzePhoto,
  onBookService,
  onUseSamplePhoto,
  onSelectService,
}: FixoraShowcaseProps) {
  const [selected, setSelected] = useState(0);
  const [photo, setPhoto] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [analysisMessage, setAnalysisMessage] = useState("");
  const picker = useRef<HTMLInputElement>(null);
  const fault = faults[selected];

  const choose = (file?: File) => {
    if (!file) return;
    if (preview.startsWith("blob:")) URL.revokeObjectURL(preview);
    setPhoto(file);
    setPreview(URL.createObjectURL(file));
    onChoosePhoto?.(file);
  };

  const useSample = async (serviceName: string) => {
    const item = faults.find(entry => entry.service === serviceName) || fault;
    try {
      const response = await fetch(item.image);
      if (!response.ok) throw new Error("Sample photo unavailable");
      const blob = await response.blob();
      choose(new File([blob], item.image.split("/").pop() || "fault-sample.jpg", { type: blob.type || "image/jpeg" }));
      onUseSamplePhoto?.(serviceName);
    } catch {
      onUseSamplePhoto?.(serviceName);
    }
  };

  return (
    <section className="fx-showcase">
      <div className="fx-showcase-heading">
        <div><span className="fx-eyebrow">FIXORA • SMART HOME SERVICES</span>
          <h2>Your home, <span>in expert hands.</span></h2>
          <p>Show us the problem. Let our service experts take it from here.</p>
        </div>
        <span className="fx-dispatch"><i /> Dispatch network</span>
      </div>

      <div className="fx-showcase-grid">
        <article className="fx-triage">
          <div className="fx-triage-top"><span>✦ AI FAULT TRIAGE</span><span>PHOTO FIRST</span></div>
          <div className="fx-fault-tabs">
            {faults.map((item, i) => <button key={item.name}
              className={selected === i ? "selected" : ""}
              onClick={() => { setSelected(i); setPhoto(null); if (preview.startsWith("blob:")) URL.revokeObjectURL(preview); setPreview(""); void useSample(item.service); }}
              type="button">{item.name}</button>)}
          </div>
          <div className="fx-fault-image" onDragOver={event => event.preventDefault()} onDrop={event => { event.preventDefault(); choose(event.dataTransfer.files?.[0]); }}>
            <img src={preview || fault.image} alt={fault.name} />
            <span className="fx-image-tag">AI VISUAL TRIAGE</span>
            <span className="fx-price-lock-pill">🔒 Price lock at booking</span>
            <span className="fx-drop-hint">Drop a fault photo here or choose a sample</span>
          </div>
          <h3>{fault.name}</h3>
          <p>{analysisMessage || fault.diagnosis}</p>
          <div className="fx-triage-meta"><span>◷ {fault.time}</span><span>Price confirmed during booking</span></div>
          <input ref={picker} hidden type="file" accept="image/*"
            aria-label="Choose fault photo" onChange={e => choose(e.target.files?.[0])} />
          <div className="fx-triage-actions">
            <button type="button" onClick={() => picker.current?.click()}>Choose Photo</button>
            <button type="button" onClick={() => void useSample(fault.service)}>Use Sample Photo</button>
            <button type="button" onClick={() => { if (!photo) return; if (onAnalyzePhoto) onAnalyzePhoto(photo); else setAnalysisMessage(`Sample visual assessment: ${fault.diagnosis}. Estimated visit: ${fault.time}. Final diagnosis and quote are confirmed after inspection.`); }} disabled={!photo}>Analyze Photo</button>
          </div>
          <button className="fx-book-main" type="button" onClick={() => { if (!photo) void useSample(fault.service); onBookService?.(fault.service); }}>Continue to Booking →</button>
        </article>

        <div className="fx-service-area">
          <div className="fx-service-heading"><div><span className="fx-eyebrow">EXPLORE FIXORA</span><h3>Services for every need</h3></div></div>
          <div className="fx-service-grid">
            {services.map(service => <button type="button" key={service.id}
              className="fx-service-card" onClick={() => { onSelectService?.(service); onBookService?.(service.serviceTitle || service.name); }}>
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
