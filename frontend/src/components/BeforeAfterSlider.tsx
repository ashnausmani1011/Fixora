import React, { useState } from 'react';
import './FixoraExtras.css';

interface BeforeAfterSliderProps {
  beforeImage: string;
  afterImage?: string;
  title: string;
  beforeLabel?: string;
  afterLabel?: string;
  resolutionSummary?: string;
}

export const BeforeAfterSlider: React.FC<BeforeAfterSliderProps> = ({
  beforeImage,
  afterImage,
  title,
  beforeLabel = 'Before (Fault)',
  afterLabel = 'Sample outcome',
  resolutionSummary = 'Photorealistic illustrative sample only — not a record of a completed Fixora job.',
}) => {
  const [position, setPosition] = useState<number>(52);
  const [beforeError, setBeforeError] = useState(false);
  const [afterError, setAfterError] = useState(false);

  return (
    <div className="fx-ba-card">
      <div className="fx-ba-header">
        <h4>{title}</h4>
        <span>Drag slider ({position}%)</span>
      </div>

      <p className="fx-ba-disclaimer">{resolutionSummary}</p>
      <div className="fx-ba-stage">
        <div className="fx-ba-after">
          {afterImage && !afterError ? (
            <img
              src={afterImage}
              alt={`${title} after repair`}
              onError={() => setAfterError(true)}
            />
          ) : (
            <div className="fx-ba-restored-panel">
              <strong>After sample unavailable</strong>
              <p>No photo-realistic outcome sample is available for this service yet.</p>
            </div>
          )}
          <span className="fx-ba-badge fx-ba-badge-after">{afterLabel}</span>
        </div>

        <div
          className="fx-ba-before"
          style={{ clipPath: `inset(0 ${100 - position}% 0 0)` }}
        >
          {!beforeError ? (
            <img
              src={beforeImage}
              alt={`${title} before repair`}
              onError={() => setBeforeError(true)}
            />
          ) : (
            <div className="fx-ba-restored-panel">
              <strong>Before image unavailable</strong>
            </div>
          )}
          <span className="fx-ba-badge fx-ba-badge-before">{beforeLabel}</span>
        </div>

        <div className="fx-ba-divider" style={{ left: `${position}%` }}>
          <div className="fx-ba-knob">↔</div>
        </div>

        <input
          type="range"
          min={5}
          max={95}
          value={position}
          aria-label={`Compare before and after for ${title}`}
          onChange={(e) => setPosition(Number(e.target.value))}
          className="fx-ba-range"
        />
      </div>
    </div>
  );
};

export default BeforeAfterSlider;
