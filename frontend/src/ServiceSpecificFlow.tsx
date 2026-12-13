import type { ChangeEvent } from 'react'

interface ServiceSpecificFlowProps {
  groupId: string
  serviceTitle: string
  value: Record<string, string>
  onChange: (value: Record<string, string>) => void
}

type Field = {
  key: string
  label: string
  placeholder?: string
  options?: string[]
  type?: 'text' | 'number' | 'tel'
}

function FieldInput({
  field,
  value,
  onChange,
}: {
  field: Field
  value: string
  onChange: (event: ChangeEvent<HTMLInputElement | HTMLSelectElement>) => void
}) {
  return (
    <label className="service-detail-field">
      <span>{field.label}</span>
      {field.options ? (
        <select value={value} onChange={onChange}>
          <option value="">Choose one</option>
          {field.options.map((option) => <option key={option}>{option}</option>)}
        </select>
      ) : (
        <input
          type={field.type ?? 'text'}
          inputMode={field.type === 'number' ? 'numeric' : undefined}
          value={value}
          onChange={onChange}
          placeholder={field.placeholder}
        />
      )}
    </label>
  )
}

function FlowFields({
  fields,
  value,
  onChange,
}: {
  fields: Field[]
  value: Record<string, string>
  onChange: ServiceSpecificFlowProps['onChange']
}) {
  return (
    <div className="service-detail-grid">
      {fields.map((field) => (
        <FieldInput
          key={field.key}
          field={field}
          value={value[field.key] ?? ''}
          onChange={(event) => onChange({ ...value, [field.key]: event.target.value })}
        />
      ))}
    </div>
  )
}

function ServiceFields({
  intro,
  fields,
  ...props
}: ServiceSpecificFlowProps & { intro: string; fields: Field[] }) {
  return (
    <>
      <p className="service-flow-intro">{intro}</p>
      <FlowFields {...props} fields={fields} />
    </>
  )
}

const vehicleFields: Field[] = [
  { key: 'vehicleType', label: 'Vehicle type', options: ['Hatchback', 'Sedan', 'SUV', 'Bike', 'Scooter', 'Other'] },
  { key: 'vehicleNumber', label: 'Vehicle registration number', placeholder: 'e.g. MH 02 AB 1234' },
]

export default function ServiceSpecificFlow(props: ServiceSpecificFlowProps) {
  const title = props.serviceTitle.toLowerCase()
  const { groupId } = props

  // Delivery services: the common service address is the pickup point.
  // These fields collect only the separate destination and hand-off details.
  if (groupId === 'doc-delivery') {
    if (title.includes('gift')) return <ServiceFields {...props}
      intro="Gift delivery: your common service address is the pickup point. Add where the gift should be delivered and who will receive it."
      fields={[
        { key: 'deliveryAddress', label: 'Recipient full delivery address', placeholder: 'Building, street, area, city and PIN code' },
        { key: 'recipientName', label: 'Recipient name', placeholder: 'Name of person receiving the gift' },
        { key: 'recipientPhone', label: 'Recipient contact number', type: 'tel', placeholder: '+91…' },
        { key: 'giftDescription', label: 'Gift description (optional)', placeholder: 'e.g. wrapped flower bouquet; no need to mention value' },
        { key: 'deliveryInstructions', label: 'Delivery instructions (optional)', placeholder: 'Preferred hand-off or time note' },
      ]} />

    if (title.includes('parcel')) return <ServiceFields {...props}
      intro="Parcel delivery: the common service address is the pickup point. Add the recipient's full destination and package details."
      fields={[
        { key: 'deliveryAddress', label: 'Recipient full delivery address', placeholder: 'Building, street, area, city and PIN code' },
        { key: 'recipientName', label: 'Recipient name', placeholder: 'Name of receiver' },
        { key: 'recipientPhone', label: 'Recipient contact number', type: 'tel', placeholder: '+91…' },
        { key: 'parcelSize', label: 'Parcel size', options: ['Small envelope', 'Small parcel', 'Medium parcel', 'Large parcel'] },
        { key: 'parcelWeight', label: 'Approximate weight (optional)', placeholder: 'e.g. 1 kg' },
        { key: 'deliveryInstructions', label: 'Handling instructions (optional)', placeholder: 'Fragile / keep upright / hand over personally' },
      ]} />

    if (title.includes('document')) return <ServiceFields {...props}
      intro="Document delivery: use a sealed envelope. Never enter Aadhaar, passport, bank details or other private document contents."
      fields={[
        { key: 'deliveryAddress', label: 'Recipient full delivery address', placeholder: 'Building, street, area, city and PIN code' },
        { key: 'recipientName', label: 'Recipient name', placeholder: 'Name of receiver' },
        { key: 'recipientPhone', label: 'Recipient contact number', type: 'tel', placeholder: '+91…' },
        { key: 'envelopeCount', label: 'Number of sealed envelopes', type: 'number', placeholder: 'e.g. 1' },
        { key: 'handoff', label: 'Handover preference', options: ['Hand directly to recipient', 'Leave with reception (with permission)', 'Call on arrival'] },
      ]} />

    if (title.includes('medicine')) return <ServiceFields {...props}
      intro="Medicine delivery: the common service address is the pickup point (such as a pharmacy). Add the delivery destination. Do not upload prescriptions or private medical records here."
      fields={[
        { key: 'deliveryAddress', label: 'Delivery address', placeholder: 'Full destination address and PIN code' },
        { key: 'recipientName', label: 'Recipient name', placeholder: 'Name of receiver' },
        { key: 'recipientPhone', label: 'Recipient contact number', type: 'tel', placeholder: '+91…' },
        { key: 'medicinePickupReady', label: 'Pickup arrangement', options: ['Order is prepaid and ready', 'Payment / collection needs coordination', 'I will confirm with the pharmacy'] },
        { key: 'deliveryInstructions', label: 'Delivery instructions (optional)', placeholder: 'Safe hand-off instructions' },
      ]} />

    if (title.includes('essentials')) return <ServiceFields {...props}
      intro="Essentials delivery: the common service address is the pickup point. List the items and provide the destination address."
      fields={[
        { key: 'itemList', label: 'Items to collect', placeholder: 'e.g. groceries, toiletries, household essentials' },
        { key: 'deliveryAddress', label: 'Delivery address', placeholder: 'Full destination address and PIN code' },
        { key: 'recipientName', label: 'Recipient name (optional)', placeholder: 'Name of receiver' },
        { key: 'recipientPhone', label: 'Recipient contact number (optional)', type: 'tel', placeholder: '+91…' },
        { key: 'budget', label: 'Purchase budget (optional)', placeholder: '₹ amount; keep receipts' },
      ]} />

    return <ServiceFields {...props}
      intro="Print, Xerox and courier: tell us the print job or sealed package hand-off and where the completed work should go. Do not enter private document contents."
      fields={[
        { key: 'jobType', label: 'Required service', options: ['Print', 'Photocopy / Xerox', 'Print and courier', 'Courier an already sealed package'] },
        { key: 'printSpecs', label: 'Print specifications (if applicable)', placeholder: 'Pages, copies, black & white / colour, single / double-sided' },
        { key: 'deliveryAddress', label: 'Delivery address (if delivery is needed)', placeholder: 'Full destination address and PIN code' },
        { key: 'recipientPhone', label: 'Recipient contact number (optional)', type: 'tel', placeholder: '+91…' },
      ]} />
  }

  if (groupId === 'queue-buddy') return <ServiceFields {...props}
    intro="The selected queue service already identifies the purpose. Enter the exact office or branch location and any appointment reference (never share passwords or OTPs)."
    fields={[
      { key: 'officeBranch', label: 'Office / branch name', placeholder: 'e.g. RTO Wadala / Passport Seva Kendra' },
      { key: 'appointment', label: 'Appointment / token reference (optional)', placeholder: 'Reference number only; no passwords or OTPs' },
      { key: 'visitRequirement', label: 'What should the provider do?', options: ['Wait in queue only', 'Queue and guide me when I arrive', 'Queue and coordinate hand-off (where permitted)'] },
      { key: 'waitPlan', label: 'Expected wait preference', options: ['Up to 1 hour', 'Up to 2 hours', 'Flexible; contact me with updates'] },
      { key: 'queueNotes', label: 'Additional instructions (optional)', placeholder: 'Counter, department or public instructions' },
    ]} />

  if (groupId === 'car-care') {
    if (title.includes('puc') || title.includes('pollution')) return <ServiceFields {...props}
      intro="PUC check: the common service address is where the vehicle will be collected or inspected. Vehicle details help the provider prepare."
      fields={[...vehicleFields,
        { key: 'fuelType', label: 'Fuel type', options: ['Petrol', 'Diesel', 'CNG', 'LPG', 'Electric', 'Hybrid'] },
        { key: 'pucPreference', label: 'PUC centre preference (optional)', placeholder: 'Preferred nearby authorised centre' },
        { key: 'vehicleAvailability', label: 'Vehicle availability', options: ['Vehicle will be present at the address', 'Coordinate a pickup with me'] },
      ]} />

    if (title.includes('fuel')) return <ServiceFields {...props}
      intro="Fuel assistance: confirm the vehicle and fuel requirement. Fuel transport and dispensing must follow applicable safety and legal rules; provider confirms what is possible."
      fields={[...vehicleFields,
        { key: 'fuelType', label: 'Fuel type', options: ['Petrol', 'Diesel', 'Other / discuss with provider'] },
        { key: 'fuelQuantity', label: 'Approximate quantity', options: ['Up to 2 litres', '2–5 litres', 'More than 5 litres (confirm availability)'] },
        { key: 'fuelIssue', label: 'Reason for request', options: ['Vehicle ran out of fuel', 'Planned assistance', 'Other'] },
      ]} />

    if (title.includes('service drop')) return <ServiceFields {...props}
      intro="Car service drop: your common service address is the vehicle pickup point. Add the service centre destination and vehicle details."
      fields={[...vehicleFields,
        { key: 'serviceCentre', label: 'Service centre full address', placeholder: 'Garage name, street, area and PIN code' },
        { key: 'vehicleIssue', label: 'Reported issue / requested service', placeholder: 'Routine service, brake check, noise…' },
        { key: 'keyHandoff', label: 'Key handover preference', options: ['Hand over in person', 'Coordinate directly with service centre'] },
      ]} />

    if (title.includes('pickup / drop')) return <ServiceFields {...props}
      intro="Car pickup and drop: enter both endpoints. Your common service address is the pickup point."
      fields={[...vehicleFields,
        { key: 'dropAddress', label: 'Drop-off full address', placeholder: 'Full destination address and PIN code' },
        { key: 'pickupContact', label: 'Pickup contact number', type: 'tel', placeholder: '+91…' },
        { key: 'dropContact', label: 'Drop-off contact number (optional)', type: 'tel', placeholder: '+91…' },
        { key: 'vehicleCondition', label: 'Vehicle condition / handover notes', placeholder: 'Visible damage, fuel level, keys or parking details' },
      ]} />

    return <ServiceFields {...props}
      intro="Car wash: your common service address is where the vehicle will be washed. Choose the vehicle and wash preference."
      fields={[...vehicleFields,
        { key: 'washType', label: 'Wash preference', options: ['Exterior wash', 'Interior cleaning', 'Interior and exterior', 'Full detailing (confirm quote)'] },
        { key: 'parkingAccess', label: 'Water / parking access', options: ['Water and wash area available', 'Parking only; discuss arrangement', 'Please contact me first'] },
        { key: 'washNotes', label: 'Special instructions (optional)', placeholder: 'Access, society rules or delicate areas' },
      ]} />
  }

  if (groupId === 'home-fix' || groupId === 'emergency') {
    if (title.includes('electrician')) return <ServiceFields {...props}
      intro="The selected service already tells us this is electrical work. Describe the fault and where it is located."
      fields={[
        { key: 'issueLocation', label: 'Where is the electrical issue?', options: ['Main meter / MCB', 'Switchboard / socket', 'Fan / light', 'Appliance connection', 'Other'] },
        { key: 'issueDetails', label: 'What is happening?', placeholder: 'Power trip, sparking, no power, loose switch…' },
        { key: 'powerStatus', label: 'Current power status', options: ['Power is off', 'Partial power', 'Power is on; issue is isolated'] },
        { key: 'safetyNote', label: 'Safety note (optional)', placeholder: 'Smoke, burning smell or other immediate hazard' },
      ]} />
    if (title.includes('plumber')) return <ServiceFields {...props}
      intro="The selected service already tells us this is plumbing work. Describe the fixture and issue."
      fields={[
        { key: 'fixture', label: 'Where is the plumbing issue?', options: ['Kitchen sink', 'Bathroom / toilet', 'Water tank / motor', 'Pipe / main line', 'Other'] },
        { key: 'leakType', label: 'Issue details', placeholder: 'Leak, blockage, low pressure, broken tap…' },
        { key: 'waterSupply', label: 'Water supply status', options: ['Main valve closed', 'Water supply on', 'Not sure'] },
      ]} />
    if (title.includes('ac service')) return <ServiceFields {...props}
      intro="AC service is already selected. Share the unit type and symptoms so the technician can prepare."
      fields={[
        { key: 'acType', label: 'AC type', options: ['Split AC', 'Window AC', 'Central / ducted', 'Other'] },
        { key: 'acIssue', label: 'Service required', options: ['General servicing', 'Not cooling', 'Water leakage', 'Noise / smell', 'Installation / uninstallation'] },
        { key: 'acCount', label: 'Number of AC units', type: 'number', placeholder: 'e.g. 1' },
      ]} />
    if (title.includes('carpenter')) return <ServiceFields {...props}
      intro="Carpentry is selected. Describe the furniture or woodwork and what needs to be done."
      fields={[
        { key: 'woodwork', label: 'Work item', options: ['Door / lock fitting', 'Wardrobe / cabinet', 'Bed / table / chair', 'Shelf / wall mounting', 'Other'] },
        { key: 'workDetails', label: 'Work details', placeholder: 'Repair, assembly, measurement or fitting details' },
      ]} />
    if (title.includes('painter')) return <ServiceFields {...props}
      intro="Painting is selected. Share the area size and paint-work preference."
      fields={[
        { key: 'paintArea', label: 'Area to paint', options: ['One wall', 'One room', 'Multiple rooms', 'Exterior / balcony', 'Other'] },
        { key: 'surfaceCondition', label: 'Surface condition', options: ['New / smooth', 'Peeling / damp patches', 'Needs putty / repair', 'Not sure'] },
        { key: 'paintSupply', label: 'Paint material', options: ['I will provide paint', 'Provider to advise / quote', 'Need help choosing'] },
      ]} />
    if (title.includes('deep cleaning')) return <ServiceFields {...props}
      intro="Deep cleaning is selected. Choose the areas and approximate property size."
      fields={[
        { key: 'cleaningAreas', label: 'Areas to clean', options: ['Kitchen', 'Bathrooms', 'Full home', 'Sofa / upholstery', 'Move-in / move-out'] },
        { key: 'homeSize', label: 'Home size', options: ['1 BHK', '2 BHK', '3 BHK', '4+ BHK', 'Single room / other'] },
        { key: 'cleaningNotes', label: 'Special cleaning needs (optional)', placeholder: 'Grease, hard-water stains, pet hair…' },
      ]} />
    if (title.includes('appliance')) return <ServiceFields {...props}
      intro="Appliance repair is selected. Identify the appliance and describe the fault."
      fields={[
        { key: 'appliance', label: 'Appliance', options: ['Refrigerator', 'Washing machine', 'Microwave', 'Water purifier', 'Geyser', 'Other'] },
        { key: 'applianceIssue', label: 'What is wrong?', placeholder: 'Not starting, noise, leakage, error code…' },
        { key: 'warranty', label: 'Warranty status', options: ['Under warranty', 'Out of warranty', 'Not sure'] },
      ]} />
    if (title.includes('pest control')) return <ServiceFields {...props}
      intro="Pest control is selected. Identify the pest and affected area. Keep children and pets away as advised by the professional."
      fields={[
        { key: 'pestType', label: 'Pest type', options: ['Cockroaches', 'Termites', 'Mosquitoes', 'Rodents', 'Bed bugs', 'Other / not sure'] },
        { key: 'affectedArea', label: 'Affected area', options: ['Kitchen', 'Bedroom', 'Bathroom', 'Whole home', 'Outdoor area'] },
        { key: 'petsAtHome', label: 'Pets / children at home?', options: ['Yes', 'No'] },
      ]} />
    if (title.includes('locksmith')) return <ServiceFields {...props}
      intro="Locksmith help is selected. Share the lock type and whether anyone is at risk. Do not share access codes."
      fields={[
        { key: 'lockType', label: 'Lock type', options: ['Main door', 'Bedroom / internal door', 'Vehicle lock', 'Digital lock', 'Other'] },
        { key: 'lockIssue', label: 'Issue', options: ['Locked out', 'Key broken / lost', 'Lock damaged', 'Lock replacement'] },
        { key: 'accessSafety', label: 'Is anyone in immediate danger?', options: ['Yes', 'No'] },
      ]} />
    return <ServiceFields {...props}
      intro="Describe the urgent home issue briefly. If there is immediate danger, contact local emergency services as well."
      fields={[
        { key: 'urgentIssue', label: 'What is happening?', placeholder: 'Briefly describe the urgent issue' },
        { key: 'safeAccess', label: 'Is the location safe to access?', options: ['Yes', 'No / unsure'] },
        { key: 'emergencyContact', label: 'Contact number (optional)', type: 'tel', placeholder: '+91…' },
      ]} />
  }

  if (groupId === 'beauty') return <ServiceFields {...props}
    intro={`${props.serviceTitle} is already selected. Your common service address is where the professional should visit. Add only preferences.`}
    fields={[
      { key: 'providerPreference', label: 'Professional preference (optional)', options: ['No preference', 'Woman professional', 'Man professional'] },
      { key: 'beautyNotes', label: 'Style / product preferences (optional)', placeholder: 'Hair length/style, nail finish, product sensitivity…' },
      { key: 'toolsPreference', label: 'Equipment preference', options: ['Professional brings required kit', 'I have some equipment', 'Discuss before confirmation'] },
    ]} />

  if (groupId === 'tutor') return <ServiceFields {...props}
    intro={`${props.serviceTitle} is already selected. Tell us about the learner and session requirements.`}
    fields={[
      { key: 'grade', label: 'Class / grade', placeholder: 'e.g. Class 8' },
      { key: 'subject', label: 'Subject', placeholder: 'Maths, English, Science…' },
      { key: 'curriculum', label: 'Board / curriculum', options: ['CBSE', 'ICSE', 'State board', 'Other'] },
      { key: 'sessionMode', label: 'Session preference', options: ['At home', 'Online', 'Discuss with tutor'] },
      { key: 'learningGoal', label: 'Topic / learning goal (optional)', placeholder: 'Chapter or concept to focus on' },
    ]} />

  if (groupId === 'elder-care') return <ServiceFields {...props}
    intro={`${props.serviceTitle} is already selected. Share the outing details and the support required. This is companionship, not medical care.`}
    fields={[
      { key: 'destination', label: 'Destination / appointment place', placeholder: 'Hospital, market, bank or public location' },
      { key: 'mobility', label: 'Mobility support', options: ['No special support', 'Walking support', 'Wheelchair accessible route'] },
      { key: 'familyContact', label: 'Family contact number', type: 'tel', placeholder: '+91…' },
      { key: 'companionNotes', label: 'Additional instructions (optional)', placeholder: 'Meeting point or assistance notes' },
    ]} />

  if (groupId === 'home-staff') {
    if (title.includes('babysitter')) return <ServiceFields {...props}
      intro="Babysitter is selected. Share the child's age range, hours and care instructions. Do not enter sensitive identity details."
      fields={[
        { key: 'childAge', label: 'Child age', placeholder: 'e.g. 3 years' },
        { key: 'hours', label: 'Duration', options: ['2 hours', '4 hours', '8 hours', 'Full day'] },
        { key: 'childrenCount', label: 'Number of children', type: 'number', placeholder: 'e.g. 1' },
        { key: 'careNotes', label: 'Care instructions (optional)', placeholder: 'Routine, allergies to communicate in person, emergency contact…' },
      ]} />
    return <ServiceFields {...props}
      intro="Maid booking is selected. Choose the household tasks and duration."
      fields={[
        { key: 'tasks', label: 'Household tasks', options: ['Sweeping / mopping', 'Utensils and kitchen', 'Bathroom cleaning', 'General dusting', 'Multiple tasks'] },
        { key: 'hours', label: 'Duration', options: ['2 hours', '4 hours', '8 hours', 'Full day'] },
        { key: 'homeSize', label: 'Home size', options: ['1 BHK', '2 BHK', '3 BHK', '4+ BHK'] },
        { key: 'householdNotes', label: 'Additional instructions (optional)', placeholder: 'Supplies available, access or task details' },
      ]} />
  }

  if (groupId === 'personal-assistant') {
    if (title.includes('airport pickup')) return <ServiceFields {...props}
      intro="Airport pickup is selected. Add the flight arrival details and where the passenger should be dropped."
      fields={[
        { key: 'flightNumber', label: 'Flight number (optional)', placeholder: 'e.g. AI 101' },
        { key: 'arrivalDateTime', label: 'Arrival date and time', placeholder: 'Date and local arrival time' },
        { key: 'passengerName', label: 'Passenger name', placeholder: 'Name of passenger' },
        { key: 'passengerPhone', label: 'Passenger contact number', type: 'tel', placeholder: '+91…' },
        { key: 'dropAddress', label: 'Drop-off full address', placeholder: 'Full destination address and PIN code' },
        { key: 'luggage', label: 'Luggage', options: ['Cabin bag only', '1–2 bags', '3+ bags'] },
      ]} />
    if (title.includes('courier receive')) return <ServiceFields {...props}
      intro="Courier receiving is selected. The common service address is the receiving location. Share the courier company and authorised hand-off instructions."
      fields={[
        { key: 'courierCompany', label: 'Courier company (optional)', placeholder: 'Courier provider name' },
        { key: 'trackingLast4', label: 'Last 4 characters of tracking ID (optional)', placeholder: 'Do not share full tracking or OTP' },
        { key: 'handoffPreference', label: 'Handover preference', options: ['Receive and keep safely for my collection', 'Receive and deliver to another address'] },
        { key: 'deliveryAddress', label: 'Further delivery address (if needed)', placeholder: 'Full destination address and PIN code' },
      ]} />
    if (title.includes('pet to vet')) return <ServiceFields {...props}
      intro="Pet-to-vet assistance is selected. Add pet and clinic details. Use a suitable carrier or leash for safe transport."
      fields={[
        { key: 'petType', label: 'Pet type', options: ['Dog', 'Cat', 'Bird', 'Other'] },
        { key: 'petSize', label: 'Pet size', options: ['Small', 'Medium', 'Large'] },
        { key: 'vetAddress', label: 'Vet clinic full address', placeholder: 'Clinic name, street, area and PIN code' },
        { key: 'appointmentTime', label: 'Appointment date / time (optional)', placeholder: 'Date and time' },
        { key: 'petNotes', label: 'Transport notes (optional)', placeholder: 'Carrier, leash or temperament notes' },
      ]} />
    if (title.includes('form filling')) return <ServiceFields {...props}
      intro="Form-filling assistance is selected. Choose the form type only; never enter Aadhaar, bank, password or other sensitive document contents."
      fields={[
        { key: 'formType', label: 'Form type', options: ['Government application', 'Education form', 'Job application', 'Other'] },
        { key: 'language', label: 'Preferred language', options: ['English', 'Hindi', 'Marathi', 'Other'] },
        { key: 'assistanceMode', label: 'How can the provider help?', options: ['Explain the fields', 'Help type information I provide in person', 'Review for completeness'] },
      ]} />
    if (title.includes('shopping')) return <ServiceFields {...props}
      intro="Shopping help is selected. List the items, preferred store and budget. Your common service address is the starting point."
      fields={[
        { key: 'shoppingList', label: 'Shopping list', placeholder: 'Items and quantities' },
        { key: 'preferredStore', label: 'Preferred store / market (optional)', placeholder: 'Store name or area' },
        { key: 'shoppingBudget', label: 'Budget (optional)', placeholder: 'Approximate ₹ amount' },
        { key: 'shoppingDeliveryAddress', label: 'Delivery address (if different)', placeholder: 'Full destination address' },
      ]} />
    return <ServiceFields {...props}
      intro="Everyday errand is selected. Describe the task and any additional destination."
      fields={[
        { key: 'errandTask', label: 'What needs to be done?', placeholder: 'Describe the errand briefly' },
        { key: 'destination', label: 'Destination / landmark (if different)', placeholder: 'Place name and area' },
        { key: 'duration', label: 'Estimated time', options: ['Up to 1 hour', '1–2 hours', 'Half day', 'Flexible'] },
      ]} />
  }

  return null
}
