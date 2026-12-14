import { useState, type ComponentType } from 'react'
import { ArrowRight, CalendarDays, CheckCircle2, ClipboardList, House, MapPin, ShieldCheck, UserRound, Wrench, Clock3, type LucideProps } from 'lucide-react'
import './PublicLanding.css'
import { FixoraShowcase } from './components/FixoraShowcase'

type Service = { title: string; detail: string }
type Category = { id: string; title: string; detail: string; tone: string; icon: ComponentType<LucideProps>; services: readonly Service[] }
type Props = { categories: readonly Category[]; onLogin: () => void }

export default function PublicInfoLanding({ categories, onLogin }: Props) {
  const [expanded, setExpanded] = useState('home-fix')
  const [tab, setTab] = useState('home')


  const navigate = (next: string) => {
    setTab(next)
    if (next === 'login') { onLogin(); return }
    const target = next === 'home' ? 'home' : next === 'services' ? 'landing-services' : 'how-fixora-works'
    document.getElementById(target)?.scrollIntoView({ behavior: 'smooth', block: next === 'home' ? 'start' : 'center' })
  }

  return <div className="public-landing">
    <header className="public-header">
      <a className="public-brand" href="#home" onClick={(event) => { event.preventDefault(); navigate('home') }}>
        <span className="public-brand-mark">F</span>
        <span><strong>Fixora</strong><small>Every Service, One App</small></span>
      </a>
      <div className="public-header-actions">
        
        <span className="public-header-promise"><ShieldCheck size={14} /> Help for home, errands and more</span>
        <button className="public-login-button" type="button" onClick={onLogin}>Sign in</button>
      </div>
    </header>

    <main className="public-content" id="home">
      <section className="public-hero">
        <div className="public-hero-copy">
          <span className="public-kicker"><i /> YOUR EVERYDAY ASSISTANT</span>
          <h1>Make room for<br />what matters.</h1>
          <p>From home repairs to document runs and daily errands, Fixora brings helpful local services together in one place.</p>
          <div className="public-hero-actions">
            <button className="public-photo-button" type="button" onClick={onLogin}>Sign in to get started <ArrowRight size={17} /></button>
            <button className="public-speak-button" type="button" onClick={() => navigate('services')}>Explore services</button>
          </div>
          <div className="public-trust-note"><ShieldCheck size={15} /> Browse service information freely. Sign in when you want to book.</div>
          <div className="public-info-pills"><span><CheckCircle2 size={14} /> Ten service collections</span><span><CheckCircle2 size={14} /> Flexible arrival times</span><span><CheckCircle2 size={14} /> Updates in one place</span></div>
        </div>
        <div className="public-hero-art" aria-label="Fixora services overview">
          <div className="public-art-stat"><strong>10</strong><span>ways to get everyday help</span></div>
          <div className="public-art-services">
            {categories.slice(0, 4).map((category) => { const Icon = category.icon; return <div key={category.id} className="public-art-service"><span><Icon size={16} /></span><strong>{category.title}</strong><small>{category.services.length} services</small></div> })}
          </div>
          <div className="public-art-tracking"><Clock3 size={14} /><span>One place for booking updates</span></div>
        </div>
      </section>

      <section className="public-snap-fix" aria-label="Try Fixora photo diagnosis before signing in">
        <FixoraShowcase
          services={[
            { id: 'ac', name: 'AC Service', image: '/images/faults/ac-fault.jpg', eta: 'Explore AC repair', price: 'From ₹499' },
            { id: 'plumbing', name: 'Plumbing', serviceTitle: 'Plumber', image: '/images/faults/plumbing-fault.jpg', eta: 'Explore plumbing', price: 'From ₹299' },
            { id: 'electrical', name: 'Electrical', serviceTitle: 'Electrician', image: '/images/faults/electrical-fault.jpg', eta: 'Explore electrical', price: 'From ₹299' },
            { id: 'termite', name: 'Termite Control', serviceTitle: 'Pest Control', image: '/images/faults/termite-damage.jpg', eta: 'Explore pest control', price: 'From ₹799' },
            { id: 'cleaning', name: 'Cleaning', serviceTitle: 'Deep Cleaning', image: '/images/faults/cleaning-problem.jpg', eta: 'Explore cleaning', price: 'From ₹799' },
            { id: 'appliance', name: 'Appliance Repair', image: '/images/faults/appliance-fault.jpg', eta: 'Explore appliance repair', price: 'From ₹399' },
          ]}
          onBookService={() => onLogin()}
        />
      </section>

      <section className="public-services" id="landing-services">
        <div className="public-section-heading"><div><span className="public-kicker">HAR KAAM, EK APP</span><h2>One place for the little and big things.</h2><p>Explore the kinds of help Fixora brings together.</p></div></div>
        <div className="public-category-grid">
          {categories.map((category) => {
            const Icon = category.icon
            const isOpen = expanded === category.id
            return <article key={category.id} className={'public-category-card tone-' + category.tone + (category.id === 'emergency' ? ' emergency-card' : '')}>
              <button type="button" className="public-category-header" aria-expanded={isOpen} onClick={() => setExpanded(isOpen ? '' : category.id)}>
                <span className="public-category-icon"><Icon size={21} /></span>
                <span className="public-category-title"><strong>{category.title}</strong><small>{category.detail}</small></span>
                <span className="public-category-count">{category.services.length}</span>
              </button>
              {isOpen && <div className="public-service-list">{category.services.map((service) => <div className="public-service-item" key={service.title}><strong>{service.title}</strong><small>{service.detail}</small></div>)}</div>}
            </article>
          })}
        </div>
      </section>

      <section className="public-how-section" id="how-fixora-works">
        <div className="public-how-heading"><span className="public-kicker">A SIMPLE WAY TO GET HELP</span><h2>Clear steps. Less back and forth.</h2><p>Once you sign in, choosing a service and arranging the details is straightforward.</p></div>
        <div className="public-how-grid">
          <article><span><Wrench size={18} /></span><small>01</small><strong>Choose what you need</strong><p>Browse home help, delivery, queues, car care and everyday errands.</p></article>
          <article><span><CalendarDays size={18} /></span><small>02</small><strong>Pick a convenient time</strong><p>Tell Fixora where and when help should arrive. Finish time can stay flexible.</p></article>
          <article><span><ClipboardList size={18} /></span><small>03</small><strong>Follow the request</strong><p>Keep booking details and service updates together in your workspace.</p></article>
        </div>
        <div className="public-info-footer"><MapPin size={16} /><span>Local services, thoughtfully arranged</span><button type="button" onClick={onLogin}>Sign in to book <ArrowRight size={14} /></button></div>
      </section>
    </main>

    <nav className="public-bottom-nav" aria-label="Main navigation">
      <button className={tab === 'home' ? 'active' : ''} type="button" onClick={() => navigate('home')}><House size={18} /><span>Home</span></button>
      <button className={tab === 'services' ? 'active' : ''} type="button" onClick={() => navigate('services')}><Wrench size={18} /><span>Services</span></button>
      <button className={tab === 'how' ? 'active' : ''} type="button" onClick={() => navigate('how')}><ClipboardList size={18} /><span>How it works</span></button>
      <button className={tab === 'login' ? 'active' : ''} type="button" onClick={() => navigate('login')}><UserRound size={18} /><span>Sign in</span></button>
    </nav>
  </div>
}
