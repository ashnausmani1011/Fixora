import { lazy, Suspense, useCallback, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import {
  LayoutDashboard,
  ClipboardList,
  ReceiptText,
  Users,
  Settings,
  Bell,
  ArrowUpRight,
  Plus,
  Wrench,
  LogOut,
  Clock3,
  MapPin,
  RefreshCw,
  GitBranch,
  Activity,
  CheckCircle2,
  Sparkles,
  ShieldCheck,
  Mic,
  Zap,
  Search,
  ChevronDown,
  CarFront,
  Scissors,
  BookOpen,
  HeartHandshake,
  Baby,
} from "lucide-react";
import AuthScreen from "./AuthScreen";
import BookingPriceLock from "./BookingPriceLock";
import PublicInfoLanding from "./PublicInfoLanding";
import LocationPicker from "./LocationPicker";
import ProviderDashboard from "./ProviderDashboard";
import { connectRealtime } from "./realtime";
import ServiceSpecificFlow from "./ServiceSpecificFlow";
import LocalBookingSettlement from "./LocalBookingSettlement";
import AdminSOSPanel from "./AdminSOSPanel";
import AdminSOSMonitor from "./AdminSOSMonitor";
import AudioCall from "./AudioCall";

import {
  authApi,
  assistantApi,
  bookingApi,
  photoDiagnosisApi,
  taskApi,
  matchingApi,
  adminApi,
  type AdminDashboard,
  type AdminAnalytics,
  type AdminUser,
  type AdminProvider,
  type AdminProvidersQuery,
  type AdminTask,
  type AdminTasksQuery,
  type AdminUsersQuery,
  type User,
  type AssistantExtractResponse,
  type CustomerTask,
  type CustomerBooking,
  type PhotoDiagnosis,
  type CostEstimate,
  type MatchingRunResponse,
  type MatchingRunDetails,
  type AdminMatchingRun,
} from "./api";

import "./App.css";
import "./FixoraPremium.css";
import BeforeAfterSlider from "./components/BeforeAfterSlider";
import { FixoraShowcase } from "./components/FixoraShowcase";
import { BookingCommandDock } from "./components/BookingCommandDock";

const LiveTrackingCard = lazy(() => import("./LiveTrackingCard"));

const navigation = [
  { label: "Home", icon: LayoutDashboard },
  { label: "Book a service", icon: Plus },
  { label: "My Tasks", icon: ClipboardList },
  { label: "My Receipts", icon: ReceiptText },

  { label: "Providers", icon: Users },
  { label: "Matching", icon: GitBranch },
];

const adminNavigation = [
  { label: "Overview", icon: LayoutDashboard },
  { label: "Users", icon: Users },
  { label: "Providers", icon: Users },
  { label: "Tasks", icon: ClipboardList },
  { label: "Matching & Planning", icon: GitBranch },
  { label: "Reports & Analytics", icon: Activity },
  { label: "SOS Alerts", icon: ShieldCheck },
];

const serviceCategories = [
  {
    id: "home-fix",
    title: "Home Fix",
    detail: "Repairs, maintenance and cleaning",
    icon: Wrench,
    tone: "gold",
    services: [
      {
        title: "Electrician",
        detail: "Wiring, switches and repairs",
        prompt: "I need an electrician",
      },
      {
        title: "Plumber",
        detail: "Leaks, taps and fittings",
        prompt: "I need a plumber",
      },
      {
        title: "AC Service",
        detail: "AC repair and maintenance",
        prompt: "I need AC service",
      },
      {
        title: "Carpenter",
        detail: "Furniture and woodwork",
        prompt: "I need a carpenter",
      },
      {
        title: "Painter",
        detail: "Room and home painting",
        prompt: "I need a painter",
      },
      {
        title: "Deep Cleaning",
        detail: "A detailed home clean",
        prompt: "I need deep cleaning",
      },
      {
        title: "Appliance Repair",
        detail: "Diagnose and repair appliances",
        prompt: "I need appliance repair",
      },
      {
        title: "Pest Control",
        detail: "Home pest inspection and treatment",
        prompt: "I need pest control",
      },
    ],
  },
  {
    id: "doc-delivery",
    title: "Doc & Delivery",
    detail: "Documents, parcels and essentials",
    icon: ClipboardList,
    tone: "gold",
    services: [
      {
        title: "Document Delivery",
        detail: "Sealed pickup and recipient handoff",
        prompt: "I need secure document delivery",
      },
      {
        title: "Parcel Delivery",
        detail: "Send a parcel across town",
        prompt: "I need parcel delivery",
      },
      {
        title: "Gift Delivery",
        detail: "Send a gift to someone",
        prompt: "I need gift delivery",
      },
      {
        title: "Medicine Delivery",
        detail: "Everyday essentials delivered",
        prompt: "I need medicine or grocery delivery",
      },
      {
        title: "Essentials Delivery",
        detail: "Send daily essentials to someone",
        prompt: "I need essentials delivered",
      },
      {
        title: "Print/Xerox/Courier",
        detail: "Print, copy or send documents",
        prompt: "I need print, xerox or courier service",
      },
    ],
  },
  {
    id: "queue-buddy",
    title: "Queue Buddy",
    detail: "Someone to wait in line for you",
    icon: Clock3,
    tone: "gold",
    services: [
      {
        title: "Bank Queue",
        detail: "Wait at a bank counter",
        prompt: "I need queue assistance at a bank",
      },
      {
        title: "Aadhaar Center Queue",
        detail: "Queue support at an Aadhaar centre",
        prompt: "I need queue assistance at an Aadhaar centre",
      },
      {
        title: "Passport Office Queue",
        detail: "Queue support at a passport office",
        prompt: "I need queue assistance at a passport office",
      },
      {
        title: "RTO Queue",
        detail: "Wait at an RTO office",
        prompt: "I need queue assistance at an RTO",
      },
      {
        title: "Hospital Queue",
        detail: "Queue support at a hospital",
        prompt: "I need queue assistance at a hospital",
      },
      {
        title: "Temple Queue",
        detail: "Queue support at a temple",
        prompt: "I need queue assistance at a temple",
      },
      {
        title: "Ticket Counter Queue",
        detail: "Wait at a ticket counter",
        prompt: "I need queue assistance at a ticket counter",
      },
      {
        title: "Any Office Queue",
        detail: "Queue support for another office",
        prompt: "I need queue assistance at another office",
      },
    ],
  },
  {
    id: "car-care",
    title: "Car Care",
    detail: "Vehicle errands and pickup help",
    icon: CarFront,
    tone: "gold",
    services: [
      {
        title: "Car Wash",
        detail: "Wash and return your vehicle",
        prompt: "I need a car wash",
      },
      {
        title: "Car Service Drop",
        detail: "Take your car to a service centre",
        prompt: "I need my car taken for service",
      },
      {
        title: "Fuel Delivery",
        detail: "Arrange a fuel station visit",
        prompt: "I need fuel delivery assistance",
      },
      {
        title: "PUC / Pollution Check",
        detail: "Get a pollution certificate check",
        prompt: "I need a PUC pollution check",
      },
      {
        title: "Car Pickup / Drop",
        detail: "Move your vehicle between locations",
        prompt: "I need car pickup and drop",
      },
    ],
  },
  {
    id: "personal-assistant",
    title: "Personal Assistant",
    detail: "A helping hand for everyday plans",
    icon: Users,
    tone: "gold",
    services: [
      {
        title: "Shopping Help",
        detail: "Shopping and store pickups",
        prompt: "I need shopping assistance",
      },
      {
        title: "Form Filling Help",
        detail: "Help preparing a form",
        prompt: "I need help filling a form",
      },
      {
        title: "Airport Pickup",
        detail: "Coordinate an airport pickup",
        prompt: "I need airport pickup assistance",
      },
      {
        title: "Courier Receive",
        detail: "Receive a courier on your behalf",
        prompt: "I need someone to receive a courier",
      },
      {
        title: "Pet to Vet",
        detail: "Help getting your pet to the vet",
        prompt: "I need help taking my pet to a vet",
      },
      {
        title: "Everyday Errand",
        detail: "A flexible helper for small tasks",
        prompt: "I need help with an everyday errand",
      },
    ],
  },
  {
    id: "emergency",
    title: "Emergency",
    detail: "Priority help for urgent home issues",
    icon: Zap,
    tone: "emergency",
    services: [
      {
        title: "Emergency Electrician",
        detail: "Urgent electrical help · 30-min target",
        prompt: "I need an emergency electrician within 30 minutes",
        urgent: true,
      },
      {
        title: "Emergency Plumber",
        detail: "Urgent plumbing help · 30-min target",
        prompt: "I need an emergency plumber within 30 minutes",
        urgent: true,
      },
      {
        title: "Emergency Locksmith",
        detail: "Urgent lockout help · 30-min target",
        prompt: "I need an emergency locksmith within 30 minutes",
        urgent: true,
      },
      {
        title: "Urgent Home Issue",
        detail: "A fast response for an urgent home problem",
        prompt: "I need urgent help with a home issue",
        urgent: true,
      },
    ],
  },
  {
    id: "beauty",
    title: "Beauty",
    detail: "Personal care, in your own space",
    icon: Scissors,
    tone: "gold",
    services: [
      {
        title: "Haircut at Home",
        detail: "Choose a preferred time and stylist",
        prompt: "I need a haircut at home",
      },
      {
        title: "Facial at Home",
        detail: "Choose a treatment and skin preference",
        prompt: "I need a facial at home",
      },
      {
        title: "Manicure at Home",
        detail: "Nail care at a convenient time",
        prompt: "I need a manicure at home",
      },
    ],
  },
  {
    id: "tutor",
    title: "Tutor",
    detail: "Focused learning sessions at home",
    icon: BookOpen,
    tone: "gold",
    services: [
      {
        title: "Home Tutor",
        detail: "One-to-one tutoring by subject and grade",
        prompt: "I need a home tutor",
      },
      {
        title: "Homework Help",
        detail: "A guided homework session",
        prompt: "I need homework help for my child",
      },
    ],
  },
  {
    id: "elder-care",
    title: "Elder Care",
    detail: "Companionship for appointments and errands",
    icon: HeartHandshake,
    tone: "gold",
    services: [
      {
        title: "Hospital Companion",
        detail: "Accompany a parent to an appointment",
        prompt: "I need a companion for a hospital visit",
      },
      {
        title: "Market Companion",
        detail: "Support for a local outing",
        prompt: "I need a companion for my parent at the market",
      },
    ],
  },
  {
    id: "home-staff",
    title: "Maid & Babysitter",
    detail: "Hourly or daily household support",
    icon: Baby,
    tone: "gold",
    services: [
      {
        title: "Maid Booking",
        detail: "Choose household tasks and hours",
        prompt: "I need a maid for household work",
      },
      {
        title: "Babysitter Booking",
        detail: "Choose hours and child age",
        prompt: "I need a babysitter",
      },
    ],
  },
] as const;

const quickBookings = serviceCategories.flatMap((category) =>
  category.services.map((service) => ({ ...service, icon: category.icon })),
);

const requiresDropoff = (categoryName?: string | null) => {
  const name = (categoryName ?? "").trim().toLowerCase().replace(/\\s+/g, " ");
  if (!name) return false;

  // Require a second address only for services that actually move a person,
  // vehicle, parcel or item from one location to another. "Courier Receive"
  // and print/Xerox jobs can happen entirely at the service address.
  return [
    "document delivery",
    "parcel delivery",
    "gift delivery",
    "medicine delivery",
    "essentials delivery",
    "car service drop",
    "car pickup / drop",
    "car pickup and drop",
    "airport pickup",
  ].some((service) => name.includes(service)) ||
    (name.includes("courier") && !name.includes("receive") && !name.includes("print"));
};


// Each service preview must show the fault itself, never a technician/person.
const SAMPLE_SERVICE_PHOTOS: Array<{ match: string[]; url: string; label: string }> = [
  { match: ["electrician", "electrical", "wiring", "switchboard", "socket"], url: "/images/faults/electrical-fault.jpg", label: "Sample photo · damaged electrical switchboard" },
  { match: ["ac repair", "ac service", "air conditioner", "air conditioning", "split ac"], url: "/images/faults/ac-fault.jpg", label: "Sample photo · leaking / dirty AC unit" },
  { match: ["plumber", "plumbing", "tap", "pipe", "water leakage", "drain"], url: "/images/faults/plumbing-fault.jpg", label: "Sample photo · leaking tap / pipe" },
  { match: ["washing machine", "refrigerator", "fridge", "microwave", "appliance"], url: "/images/faults/appliance-fault.jpg", label: "Sample photo · faulty appliance" },
  { match: ["deep cleaning", "deep clean", "bathroom cleaning", "kitchen cleaning"], url: "/images/faults/cleaning-problem.jpg", label: "Sample photo · dirty area to be cleaned" },
  { match: ["carpenter", "carpentry", "furniture", "woodwork", "door repair"], url: "/images/faults/furniture-damage.jpg", label: "Sample photo · damaged furniture" },
  { match: ["painter", "painting", "wall repair", "damp wall"], url: "/images/faults/wall-paint-damage.jpg", label: "Sample photo · peeling wall paint" },
  { match: ["pest", "termite"], url: "/images/faults/termite-damage.jpg", label: "Sample photo · termite-damaged wood" },
  { match: ["tyre repair", "tire repair", "puncture repair", "flat tyre", "flat tire"], url: "/images/faults/vehicle-tire-damage.jpg", label: "Sample photo · damaged vehicle tyre" },
];
function getSamplePhotoForService(serviceTitle: string): { url: string; label: string } | null {
  const normalized = serviceTitle.toLowerCase().replace(/[^a-z0-9 ]/g, " ");
  // Services without a dedicated fault image (documents, queues, delivery, car wash, etc.) have no sample photo.
  return SAMPLE_SERVICE_PHOTOS.find((item) =>
    item.match.some((keyword) => normalized.includes(keyword)),
  ) ?? null;
}

const serviceCount = serviceCategories.reduce(
  (total, category) => total + category.services.length,
  0,
);

type CatalogService = {
  title: string;
  detail: string;
  prompt: string;
  urgent?: boolean;
};

function estimateCostFor(serviceName: string): CostEstimate {
  const service = serviceName.toLowerCase();
  const ranges: Array<[string[], number, number]> = [
    [["electrician", "locksmith"], 299, 1299],
    [["plumb"], 299, 1499],
    [["ac service", "air conditioner"], 499, 2499],
    [["carpenter"], 399, 1999],
    [["painter"], 799, 4999],
    [["clean"], 799, 4999],
    [["appliance", "washing machine", "refrigerator", "fridge"], 399, 2499],
    [["pest"], 799, 2999],
    [["queue"], 199, 1499],
    [["document"], 149, 599],
    [["delivery", "courier", "parcel", "gift"], 99, 999],
    [["car wash", "car care", "vehicle"], 299, 1999],
    [["assistant", "shopping", "airport", "pet", "form"], 399, 2499],
    [["emergency"], 499, 1999],
  ];
  const match = ranges.find(([keywords]) =>
    keywords.some((keyword) => service.includes(keyword)),
  );
  return {
    currency: "INR",
    estimated_min: match?.[1] ?? 299,
    estimated_max: match?.[2] ?? 1499,
    actual_total: null,
    status: "estimate_only",
  };
}

function formatRupees(amount: number) {
  return `₹${new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 }).format(amount)}`;
}

type SpeechResultEvent = {
  results: ArrayLike<ArrayLike<{ transcript: string }>>;
};

type SpeechRecognitionController = {
  lang: string;
  interimResults: boolean;
  onresult: ((event: SpeechResultEvent) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
};

type SpeechRecognitionFactory = new () => SpeechRecognitionController;

function getLocalDateInputValue() {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60_000;
  return new Date(now.getTime() - offset).toISOString().slice(0, 10);
}

function getTomorrowDateInputValue() {
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  const offset = tomorrow.getTimezoneOffset() * 60_000;
  return new Date(tomorrow.getTime() - offset).toISOString().slice(0, 10);
}

function formatDate(value: string) {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "Date unavailable";

  return date.toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

function getStatusClass(status: string) {
  const normalized = status.toLowerCase();

  if (["completed", "accepted", "confirmed"].includes(normalized)) {
    return "confirmed";
  }

  if (["on_the_way", "in_progress", "in progress"].includes(normalized)) {
    return "progress";
  }

  if (["cancelled", "rejected", "failed"].includes(normalized)) {
    return "cancelled";
  }

  return "pending";
}

function formatStatus(status: string) {
  return status
    .replaceAll("_", " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

function formatScheduledTime(minute: number) {
  const hours = Math.floor(minute / 60);
  const minutes = minute % 60;

  return new Date(2000, 0, 1, hours, minutes).toLocaleTimeString("en-IN", {
    hour: "numeric",
    minute: "2-digit",
  });
}

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [showLogin, setShowLogin] = useState(false);
  const [pendingBookingMessage, setPendingBookingMessage] = useState("");
  const [checkingSession, setCheckingSession] = useState(true);
  useEffect(() => {
    document.documentElement.dataset.theme = "light";
    localStorage.setItem("fixora-theme-v2", "light");
  }, []);

  const [customerTasks, setCustomerTasks] = useState<CustomerTask[]>([]);
  const [customerBookings, setCustomerBookings] = useState<CustomerBooking[]>(
    [],
  );
  const [selectedTask, setSelectedTask] = useState<CustomerTask | null>(null);
  useEffect(() => {
    if (!selectedTask) return;

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setSelectedTask(null);
    };
    window.addEventListener("keydown", closeOnEscape);

    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", closeOnEscape);
    };
  }, [selectedTask]);
  const [tasksLoading, setTasksLoading] = useState(false);
  const [tasksError, setTasksError] = useState("");
  const [selectingProviderId, setSelectingProviderId] = useState<string | null>(null);
  const [providerSelectionNotice, setProviderSelectionNotice] = useState("");
  const [providerSelectionError, setProviderSelectionError] = useState("");

  const [activeNav, setActiveNav] = useState("Overview");
  const [activeMobileTab, setActiveMobileTab] = useState<
    "home" | "book" | "track" | "me" | "receipts"
  >("home");
  const [request, setRequest] = useState("");
  const [serviceSearch, setServiceSearch] = useState("");
  const [serviceDate, setServiceDate] = useState(getTomorrowDateInputValue);
  const [serviceTime, setServiceTime] = useState("09:00");
  const [expandedCategoryId, setExpandedCategoryId] = useState("home-fix");
  const [selectedServiceTitle, setSelectedServiceTitle] = useState("");
  const [bookingServiceTitle, setBookingServiceTitle] = useState("Electrician");
  const [serviceFlowDetails, setServiceFlowDetails] = useState<
    Record<string, string>
  >({});
  const [bookingPhotoUrl, setBookingPhotoUrl] = useState("");
  const [bookingPhotoName, setBookingPhotoName] = useState("");
  const [bookingPhotoFile, setBookingPhotoFile] = useState<File | null>(null);
  const [photoDiagnosis, setPhotoDiagnosis] = useState<PhotoDiagnosis | null>(
    null,
  );
  const [photoDiagnosisLoading, setPhotoDiagnosisLoading] = useState(false);
  const [photoDiagnosisConfirmed, setPhotoDiagnosisConfirmed] = useState(false);
  const [photoDiagnosisEdit, setPhotoDiagnosisEdit] = useState("");
  const [bookingStep, setBookingStep] = useState(1);
  const [bookingMethod, setBookingMethod] = useState<"photo" | "manual" | "both" | null>(null);
  const [deliveryDestination, setDeliveryDestination] = useState("");
  const [voiceListening, setVoiceListening] = useState(false);
  const [submittedRequest, setSubmittedRequest] = useState("");

  const [assistantResponse, setAssistantResponse] =
    useState<AssistantExtractResponse | null>(null);

  const [conversationId, setConversationId] = useState<string | null>(null);
  const [assistantLoading, setAssistantLoading] = useState(false);
  const [assistantError, setAssistantError] = useState("");

  const [pickupLocation, setPickupLocation] = useState<{
    latitude: number;
    longitude: number;
    address: string;
  } | null>(null);

  const [taskCreating, setTaskCreating] = useState(false);

  const [createdTask, setCreatedTask] = useState<{
    id: string;
    status: string;
    startWorkCode: string | null;
    handoffCode: string | null;
    costTracking: CostEstimate | null;
  } | null>(null);
  const [handoffCodeCopied, setHandoffCodeCopied] = useState(false);

  const [profileName, setProfileName] = useState("");
  const profileLanguage = "en" as const;
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileMessage, setProfileMessage] = useState("");
  const [profileError, setProfileError] = useState("");

  const [matchingRun, setMatchingRun] = useState<MatchingRunResponse | null>(
    null,
  );
  const [matchingDetails, setMatchingDetails] =
    useState<MatchingRunDetails | null>(null);
  const [matchingLoading, setMatchingLoading] = useState(false);
  const [matchingError, setMatchingError] = useState("");
  const [planningDate, setPlanningDate] = useState(getLocalDateInputValue);
  // Admin Matching Run History
  const [adminMatchingRuns, setAdminMatchingRuns] = useState<
    AdminMatchingRun[]
  >([]);
  const [adminMatchingRunsTotal, setAdminMatchingRunsTotal] = useState(0);
  const [adminMatchingRunsLoading, setAdminMatchingRunsLoading] =
    useState(false);
  const [adminMatchingRunsError, setAdminMatchingRunsError] = useState("");
  const [adminMatchingRunsOffset, setAdminMatchingRunsOffset] = useState(0);
  const adminMatchingRunsLimit = 10;

  // Admin dashboard data
  const [adminDashboard, setAdminDashboard] = useState<AdminDashboard | null>(
    null,
  );
  const [adminAnalytics, setAdminAnalytics] = useState<AdminAnalytics | null>(
    null,
  );
  const [adminLoading, setAdminLoading] = useState(false);
  const [adminError, setAdminError] = useState("");

  // Admin Users management
  const [adminUsers, setAdminUsers] = useState<AdminUser[]>([]);
  const [adminUsersTotal, setAdminUsersTotal] = useState(0);
  const [adminUsersLoading, setAdminUsersLoading] = useState(false);
  const [adminUsersError, setAdminUsersError] = useState("");
  const [adminUsersSearch, setAdminUsersSearch] = useState("");
  const [adminUsersRole, setAdminUsersRole] = useState<
    AdminUsersQuery["role"] | ""
  >("");
  const [adminUsersOffset, setAdminUsersOffset] = useState(0);
  const adminUsersLimit = 10;
  // Admin Providers management
  const [adminProviders, setAdminProviders] = useState<AdminProvider[]>([]);
  const [adminProvidersTotal, setAdminProvidersTotal] = useState(0);
  const [adminProvidersLoading, setAdminProvidersLoading] = useState(false);
  const [adminProvidersError, setAdminProvidersError] = useState("");
  const [adminProvidersSearch, setAdminProvidersSearch] = useState("");
  const [adminProvidersStatus, setAdminProvidersStatus] = useState<
    AdminProvidersQuery["verification_status"] | ""
  >("");
  const [adminProvidersOffset, setAdminProvidersOffset] = useState(0);
  const adminProvidersLimit = 10;
  const [reviewingProviderId, setReviewingProviderId] = useState<string | null>(
    null,
  );
  const [adminTasks, setAdminTasks] = useState<AdminTask[]>([]);
  const [adminTasksTotal, setAdminTasksTotal] = useState(0);
  const [adminTasksLoading, setAdminTasksLoading] = useState(false);
  const [adminTasksError, setAdminTasksError] = useState("");
  const [adminTasksSearch, setAdminTasksSearch] = useState("");
  const [adminTasksStatus, setAdminTasksStatus] = useState<
    AdminTasksQuery["status"] | ""
  >("");
  const [adminTasksOffset, setAdminTasksOffset] = useState(0);
  const adminTasksLimit = 10;
  const [reviewingTaskId, setReviewingTaskId] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    const restoreSession = async () => {
      if (!authApi.hasSession()) {
        if (!cancelled) setCheckingSession(false);
        return;
      }

      try {
        const currentUser = await authApi.me();

        if (!cancelled) {
          setUser(currentUser);
        }
      } catch {
        authApi.logout();
      } finally {
        if (!cancelled) {
          setCheckingSession(false);
        }
      }
    };

    void restoreSession();

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!user) return;

    const timeoutId = window.setTimeout(() => {
      setProfileName(user.name);

    }, 0);

    return () => window.clearTimeout(timeoutId);
  }, [user]);

  useEffect(() => {
    if (user?.role !== "customer") return;

    let cancelled = false;

    const loadTasks = async () => {
      setTasksLoading(true);
      setTasksError("");

      try {
        const [data, bookings] = await Promise.all([
          taskApi.getMyTasks(),
          bookingApi.getMyCustomerBookings(),
        ]);

        if (!cancelled) {
          setCustomerTasks(data);
          setCustomerBookings(bookings);
        }
      } catch (error) {
        if (!cancelled) {
          setTasksError(
            error instanceof Error ? error.message : "Unable to load tasks.",
          );
        }
      } finally {
        if (!cancelled) {
          setTasksLoading(false);
        }
      }
    };

    void loadTasks();

    return () => {
      cancelled = true;
    };
  }, [user?.id, user?.role]);

  useEffect(() => {
    if (user?.role !== "customer" || activeNav !== "My Tasks") return;
    let cancelled = false;
    const refreshTracking = async () => {
      try {
        const [tasks, bookings] = await Promise.all([
          taskApi.getMyTasks(),
          bookingApi.getMyCustomerBookings(),
        ]);
        if (!cancelled) {
          setCustomerTasks(tasks);
          setCustomerBookings(bookings);
        }
      } catch {
        // Keep the last known values visible during a brief connection issue.
      }
    };
    void refreshTracking();
    const interval = window.setInterval(() => void refreshTracking(), 10_000);
    return () => {
      cancelled = true;
      window.clearInterval(interval);
    };
  }, [user?.id, user?.role, activeNav]);

  useEffect(() => {
    if (user?.role !== "admin") return;

    let cancelled = false;

    const loadAdminData = async () => {
      setAdminLoading(true);
      setAdminError("");

      try {
        const [dashboard, analytics] = await Promise.all([
          adminApi.getDashboard(),
          adminApi.getAnalytics(),
        ]);

        if (!cancelled) {
          setAdminDashboard(dashboard);
          setAdminAnalytics(analytics);
        }
      } catch (error) {
        if (!cancelled) {
          setAdminError(
            error instanceof Error
              ? error.message
              : "Unable to load admin dashboard.",
          );
        }
      } finally {
        if (!cancelled) {
          setAdminLoading(false);
        }
      }
    };

    void loadAdminData();
    const refreshAdminOverview = async () => {
      try {
        const [dashboard, analytics] = await Promise.all([
          adminApi.getDashboard(),
          adminApi.getAnalytics(),
        ]);
        if (!cancelled) {
          setAdminDashboard(dashboard);
          setAdminAnalytics(analytics);
        }
      } catch {
        // Keep the last successful admin snapshot visible during a brief reconnect.
      }
    };
    const intervalId = window.setInterval(
      () => void refreshAdminOverview(),
      10_000,
    );

    return () => {
      cancelled = true;
      window.clearInterval(intervalId);
    };
  }, [user?.id, user?.role]);

  useEffect(() => {
    if (!user) return;

    let cancelled = false;

    const refreshRealtimeData = async () => {
      try {
        if (user.role === "customer") {
          const [tasks, bookings] = await Promise.all([
            taskApi.getMyTasks(),
            bookingApi.getMyCustomerBookings(),
          ]);
          if (!cancelled) {
            setCustomerTasks(tasks);
            setCustomerBookings(bookings);
          }
        } else if (user.role === "admin") {
          const [dashboard, analytics, tasks] = await Promise.all([
            adminApi.getDashboard(),
            adminApi.getAnalytics(),
            adminApi.getTasks({
              limit: adminTasksLimit,
              offset: adminTasksOffset,
              search: adminTasksSearch.trim() || undefined,
              status: adminTasksStatus || undefined,
            }),
          ]);
          if (!cancelled) {
            setAdminDashboard(dashboard);
            setAdminAnalytics(analytics);
            setAdminTasks(tasks.tasks);
            setAdminTasksTotal(tasks.total);
          }
        }
      } catch {
        // Keep the last successful dashboard data during reconnects.
      }
    };

    const disconnect = connectRealtime(() => {
      void refreshRealtimeData();
    });

    return () => {
      cancelled = true;
      disconnect();
    };
  }, [
    user?.id,
    user?.role,
    adminTasksLimit,
    adminTasksOffset,
    adminTasksSearch,
    adminTasksStatus,
  ]);
  // Load Admin Users
  useEffect(() => {
    if (user?.role !== "admin") return;

    let cancelled = false;

    const loadUsers = async () => {
      setAdminUsersLoading(true);
      setAdminUsersError("");

      try {
        const result = await adminApi.getUsers({
          limit: adminUsersLimit,
          offset: adminUsersOffset,
          search: adminUsersSearch.trim() || undefined,
          role: adminUsersRole || undefined,
        });

        if (!cancelled) {
          setAdminUsers(result.users);
          setAdminUsersTotal(result.total);
        }
      } catch (error) {
        if (!cancelled) {
          setAdminUsersError(
            error instanceof Error ? error.message : "Unable to load users.",
          );
        }
      } finally {
        if (!cancelled) {
          setAdminUsersLoading(false);
        }
      }
    };

    const timeoutId = window.setTimeout(() => {
      void loadUsers();
    }, 250);

    return () => {
      cancelled = true;
      window.clearTimeout(timeoutId);
    };
  }, [
    user?.id,
    user?.role,
    adminUsersSearch,
    adminUsersRole,
    adminUsersOffset,
  ]);

  // Load Admin Providers
  useEffect(() => {
    if (user?.role !== "admin") return;

    let cancelled = false;

    const loadProviders = async () => {
      setAdminProvidersLoading(true);
      setAdminProvidersError("");

      try {
        const result = await adminApi.getProviders({
          limit: adminProvidersLimit,
          offset: adminProvidersOffset,
          search: adminProvidersSearch.trim() || undefined,
          verification_status: adminProvidersStatus || undefined,
        });

        if (!cancelled) {
          setAdminProviders(result.providers);
          setAdminProvidersTotal(result.total);
        }
      } catch (error) {
        if (!cancelled) {
          setAdminProvidersError(
            error instanceof Error
              ? error.message
              : "Unable to load providers.",
          );
        }
      } finally {
        if (!cancelled) {
          setAdminProvidersLoading(false);
        }
      }
    };

    const timeoutId = window.setTimeout(() => {
      void loadProviders();
    }, 250);

    return () => {
      cancelled = true;
      window.clearTimeout(timeoutId);
    };
  }, [
    user?.id,
    user?.role,
    adminProvidersSearch,
    adminProvidersStatus,
    adminProvidersOffset,
  ]);

  // Load Admin Tasks
  useEffect(() => {
    if (user?.role !== "admin") return;

    let cancelled = false;

    const loadTasks = async () => {
      setAdminTasksLoading(true);
      setAdminTasksError("");

      try {
        const result = await adminApi.getTasks({
          limit: adminTasksLimit,
          offset: adminTasksOffset,
          search: adminTasksSearch.trim() || undefined,
          status: adminTasksStatus || undefined,
        });

        if (!cancelled) {
          setAdminTasks(result.tasks);
          setAdminTasksTotal(result.total);
        }
      } catch (error) {
        if (!cancelled) {
          setAdminTasksError(
            error instanceof Error ? error.message : "Unable to load tasks.",
          );
        }
      } finally {
        if (!cancelled) {
          setAdminTasksLoading(false);
        }
      }
    };

    const timeoutId = window.setTimeout(() => {
      void loadTasks();
    }, 250);
    const refreshLiveTasks = async () => {
      try {
        const result = await adminApi.getTasks({
          limit: adminTasksLimit,
          offset: adminTasksOffset,
          search: adminTasksSearch.trim() || undefined,
          status: adminTasksStatus || undefined,
        });
        if (!cancelled) {
          setAdminTasks(result.tasks);
          setAdminTasksTotal(result.total);
        }
      } catch {
        // Keep the current task table visible while a device reconnects.
      }
    };
    const intervalId = window.setInterval(
      () => void refreshLiveTasks(),
      10_000,
    );

    return () => {
      cancelled = true;
      window.clearTimeout(timeoutId);
      window.clearInterval(intervalId);
    };
  }, [
    user?.id,
    user?.role,
    adminTasksSearch,
    adminTasksStatus,
    adminTasksOffset,
  ]);

  // Load Admin Matching Run History
  useEffect(() => {
    if (user?.role !== "admin") return;

    let cancelled = false;

    const loadMatchingRuns = async () => {
      setAdminMatchingRunsLoading(true);
      setAdminMatchingRunsError("");

      try {
        const result = await adminApi.getMatchingRuns({
          limit: adminMatchingRunsLimit,
          offset: adminMatchingRunsOffset,
        });

        if (!cancelled) {
          setAdminMatchingRuns(result.runs);
          setAdminMatchingRunsTotal(result.total);
        }
      } catch (error) {
        if (!cancelled) {
          setAdminMatchingRunsError(
            error instanceof Error
              ? error.message
              : "Unable to load matching history.",
          );
        }
      } finally {
        if (!cancelled) {
          setAdminMatchingRunsLoading(false);
        }
      }
    };

    void loadMatchingRuns();

    return () => {
      cancelled = true;
    };
  }, [user?.id, user?.role, adminMatchingRunsOffset]);

  const refreshTasks = async () => {
    setTasksLoading(true);
    setTasksError("");

    try {
      const [data, bookings] = await Promise.all([
        taskApi.getMyTasks(),
        bookingApi.getMyCustomerBookings(),
      ]);
      setCustomerTasks(data);
      setCustomerBookings(bookings);
    } catch (error) {
      setTasksError(
        error instanceof Error ? error.message : "Unable to load tasks.",
      );
    } finally {
      setTasksLoading(false);
    }
  };

  const selectRecommendedProvider = async (booking: CustomerBooking) => {
    setSelectingProviderId(booking.booking_id);
    setProviderSelectionError("");
    setProviderSelectionNotice("");
    try {
      await bookingApi.selectProvider(booking.booking_id);
      setProviderSelectionNotice(
        `${booking.provider_name} has your request. Their dashboard will update now.`,
      );
      await refreshTasks();
    } catch (error) {
      setProviderSelectionError(
        error instanceof Error ? error.message : "Unable to select this provider.",
      );
    } finally {
      setSelectingProviderId(null);
    }
  };

  const clearRoleScopedState = () => {
    setCustomerTasks([]);
    setCustomerBookings([]);
    setSelectedTask(null);
    setTasksLoading(false);
    setAdminDashboard(null);
    setAdminAnalytics(null);
    setAdminUsers([]);
    setAdminUsersTotal(0);
    setAdminProviders([]);
    setAdminProvidersTotal(0);
    setAdminTasks([]);
    setAdminTasksTotal(0);
    setAdminMatchingRuns([]);
    setAdminMatchingRunsTotal(0);
    setAdminError("");
    setAdminUsersError("");
    setAdminProvidersError("");
    setAdminTasksError("");
    setAdminMatchingRunsError("");
  };

  const handleAuthenticated = (authenticatedUser: User) => {
    clearRoleScopedState();
    setUser(authenticatedUser);
    setActiveNav("Overview");
    setActiveMobileTab("home");
    setShowLogin(false);
  };

  const handleLogout = () => {
    authApi.logout();
    clearRoleScopedState();
    setUser(null);
    setActiveNav("Overview");
    setActiveMobileTab("home");
    setRequest("");
    setSubmittedRequest("");
    setAssistantResponse(null);
    setConversationId(null);
    setPickupLocation(null);
    setCreatedTask(null);
    setDeliveryDestination("");
    setAssistantError("");
    setTasksError("");
    setProfileName("");

    setProfileMessage("");
    setProfileError("");
    setMatchingRun(null);
    setMatchingDetails(null);
    setMatchingError("");
  };

  const handleRequest = useCallback(
    async (requestMessage = request, startNewConversation = false) => {
      const message = requestMessage.trim();

      if (!message || assistantLoading) return;

      // A short service name is a catalogue choice, not an AI conversation.
      // Route it into the existing same-page booking flow so customers see
      // that service's own form, date and time controls before diagnosis.
      const simpleServiceQuery = message
        .toLowerCase()
        .replace(/[’']/g, "")
        .replace(/[^a-z0-9\s/-]/g, " ")
        .replace(/\s+/g, " ")
        .trim()
        .replace(/^(?:please )?(?:i need|need|book|find|get me|want) (?:a |an |the )?/, "")
        .replace(/\b(service|booking|please)\b/g, "")
        .replace(/\s+/g, " ")
        .trim();
      const simpleService = quickBookings.find((service) => {
        const title = service.title.toLowerCase();
        const aliases: Record<string, string[]> = {
          "plumber": ["plumbing", "tap repair", "pipe leakage"],
          "electrician": ["electrical", "electric repair"],
          "ac service": ["ac repair", "air conditioner", "air conditioning"],
          "deep cleaning": ["home cleaning", "house cleaning"],
          "appliance repair": ["washing machine repair", "fridge repair", "refrigerator repair"],
        };
        return simpleServiceQuery === title ||
          (aliases[title] ?? []).includes(simpleServiceQuery);
      });
      if (simpleService) {
        setAssistantError("");
        setSubmittedRequest("");
        setAssistantResponse(null);
        setRequest("");
        setPendingBookingMessage(simpleService.prompt);
        return;
      }

      if (
        !startNewConversation &&
        /\b(document|documents|paperwork|envelope)\b/i.test(message) &&
        /\b(deliver|delivery|courier|pickup|send)\b/i.test(message)
      ) {
        setAssistantError(
          "For private document delivery, choose its service card. The secure flow only asks for pickup and drop-off areasÃ¢â‚¬”never document contents.",
        );
        setActiveNav("Overview");
        return;
      }

      setAssistantLoading(true);
      setAssistantError("");
      setSubmittedRequest(message);
      setAssistantResponse(null);
      setCreatedTask(null);
      setHandoffCodeCopied(false);

      setRequest("");

      try {
        const response = await assistantApi.extract({
          message: pickupLocation
            ? `${message}\nPickup location: ${pickupLocation.address}`
            : message,
          language: profileLanguage,
          conversation_id: startNewConversation ? null : conversationId,
        });

        setAssistantResponse(response);
        if (activeNav === "Book")
          setBookingStep(response.ready_for_task_creation ? 3 : 2);
        setConversationId(response.conversation_id);
      } catch (error) {
        setAssistantError(
          error instanceof Error
            ? error.message
            : "Unable to prepare this service request. Please try again.",
        );
      } finally {
        setAssistantLoading(false);
      }
    },
    [activeNav, assistantLoading, conversationId, pickupLocation, profileLanguage, request],
  );

  useEffect(() => {
    if (user?.role !== "customer" || !pendingBookingMessage) return;
    const timeoutId = window.setTimeout(() => {
      const message = pendingBookingMessage;
      const matchedService = quickBookings.find(({ prompt }) =>
        message.startsWith(prompt),
      );
      setPendingBookingMessage("");
      setActiveNav("Book");
      setActiveMobileTab("book");
      setBookingStep(1);
      if (bookingPhotoUrl) URL.revokeObjectURL(bookingPhotoUrl);
      setBookingPhotoUrl("");
      setBookingPhotoFile(null);
      setBookingPhotoName("");
      setPhotoDiagnosis(null);
      setPhotoDiagnosisEdit("");
      setPhotoDiagnosisConfirmed(false);
      setPickupLocation(null);      setRequest(message);
      setAssistantResponse(null);
      setCreatedTask(null);

      setAssistantError("");
      setSelectedServiceTitle(matchedService?.title ?? "");
      if (matchedService) setBookingServiceTitle(matchedService.title);
      if (matchedService && "urgent" in matchedService && matchedService.urgent)
        setServiceDate(getLocalDateInputValue());
    }, 0);
    return () => window.clearTimeout(timeoutId);
  }, [pendingBookingMessage, user?.id, user?.role]);

  const handleVoiceInput = () => {
    const speechWindow = window as Window & {
      SpeechRecognition?: SpeechRecognitionFactory;
      webkitSpeechRecognition?: SpeechRecognitionFactory;
    };
    const Recognition =
      speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition;

    if (!Recognition) {
      setAssistantError(
        "Voice input is not supported in this browser. You can still choose a quick request or type your own.",
      );
      return;
    }

    const recognition = new Recognition();
    recognition.lang = (
      {
        en: "en-IN",
        hi: "hi-IN",
        mr: "mr-IN",
        ur: "ur-PK",
        hl: "hi-IN",
      } as const
    )[profileLanguage];
    recognition.interimResults = false;
    recognition.onresult = (event) => {
      const transcript = event.results[0]?.[0]?.transcript?.trim();
      if (transcript)
        setRequest((current) =>
          [current.trim(), transcript].filter(Boolean).join(" "),
        );
      setAssistantError("");
    };
    recognition.onerror = () => {
      setAssistantError(
        "I could not hear that clearly. Try again or choose a quick request.",
      );
      setVoiceListening(false);
    };
    recognition.onend = () => setVoiceListening(false);
    setAssistantError("");
    setVoiceListening(true);
    recognition.start();
  };

  const handleQuickBooking = (service: CatalogService) => {
    setPendingBookingMessage(service.prompt);
  };

  const startBookingDiagnosis = (
    serviceTitle = bookingServiceTitle,
    requestDetails = request,
  ) => {
    const service =
      quickBookings.find((item) => item.title === serviceTitle) ??
      quickBookings[0];
    const details = requestDetails.trim();
    const urgentService = "urgent" in service && service.urgent;
    const categoryLine = `Service category: ${service.title}.`;
    const customerNote =
      details && !details.toLowerCase().includes(service.prompt.toLowerCase())
        ? `Customer note: ${details}.`
        : "";
    const requestedDate = urgentService
      ? getLocalDateInputValue()
      : serviceDate;
    const schedule = urgentService
      ? (() => {
          const start = new Date();
          const end = new Date(start.getTime() + 30 * 60_000);
          const format = (value: Date) =>
            value.toLocaleTimeString("en-IN", {
              hour: "numeric",
              minute: "2-digit",
            });
          return `Requested date: ${requestedDate}. Provider arrival start time: ${format(start)}; urgent arrival target within 30 minutes, by ${format(end)}.`;
        })()
      : `Requested date: ${requestedDate}. Provider arrival start time: ${serviceTimeLabel}.`;
    const serviceSpecificNote = Object.entries(serviceFlowDetails)
      .filter(([, value]) => value.trim())
      .map(
        ([key, value]) =>
          `${key.replaceAll(/([A-Z])/g, " $1")}: ${value.trim()}`,
      )
      .join(". ");
    const message = `${categoryLine} ${service.prompt}. ${customerNote} ${serviceSpecificNote}. ${schedule} The work finish time is flexible.`;
    setBookingServiceTitle(service.title);
    setSelectedServiceTitle(service.title);
    setBookingStep(2);
    void handleRequest(message, true);
  };

  const updateServiceFlowDetails = (value: Record<string, string>) => {
    setServiceFlowDetails(value);
    if (bookingGroupId === "doc-delivery") {
      // Delivery forms use deliveryAddress; older form data used recipientArea.
      // Keep the shared drop-off field in sync with the actual category form.
      setDeliveryDestination(
        value.deliveryAddress?.trim() ||
        value.dropAddress?.trim() ||
        value.shoppingDeliveryAddress?.trim() ||
        value.recipientArea?.trim() ||
        "",
      );
    } else if (bookingGroupId === "car-care") {
      setDeliveryDestination(
        value.dropAddress?.trim() ||
        value.serviceCentre?.trim() ||
        "",
      );
    } else if (bookingGroupId === "personal-assistant") {
      setDeliveryDestination(
        value.dropAddress?.trim() ||
        value.vetAddress?.trim() ||
        value.deliveryAddress?.trim() ||
        "",
      );
    }
  };

  const diagnoseSelectedPhoto = async () => {
    if (!bookingPhotoFile) {
      setAssistantError("Choose a photo first, then run the diagnosis.");
      return;
    }
    setPhotoDiagnosisLoading(true);
    setAssistantError("");
    setPhotoDiagnosis(null);
    setPhotoDiagnosisEdit("");
    setPhotoDiagnosisConfirmed(false);
    try {
      const diagnosis = await photoDiagnosisApi.diagnose(
        bookingPhotoFile,
        bookingServiceTitle,
        profileLanguage,
      );
      setPhotoDiagnosis(diagnosis);
      setPhotoDiagnosisEdit(diagnosis.diagnosis);
      setRequest(
        diagnosis.confidence.toLowerCase() === "high"
          ? `Photo diagnosis: ${diagnosis.diagnosis}${diagnosis.safety_note ? ` Safety note: ${diagnosis.safety_note}` : ""}`
          : "",
      );
    } catch (error) {
      setAssistantError(
        error instanceof Error ? error.message : "Unable to analyze the selected photo.",
      );
    } finally {
      setPhotoDiagnosisLoading(false);
    }
  };

  const loadSamplePhoto = async (serviceTitle = bookingServiceTitle) => {
    setAssistantError("");
    try {
      // Load a real JPG photograph from Vite's public folder.
      const sample = getSamplePhotoForService(serviceTitle);
      if (!sample) {
        throw new Error("Sample photos are not available for this service. You can choose your own photo if needed.");
      }
      const response = await fetch(sample.url);
      if (!response.ok) {
        throw new Error(`The ${serviceTitle} sample photo could not be loaded.`);
      }
      const sampleBlob = await response.blob();
      const file = new File([sampleBlob], sample.url.split("/").pop() || "service-fault.jpg", {
        type: "image/jpeg",
      });
      if (bookingPhotoUrl) URL.revokeObjectURL(bookingPhotoUrl);
      setBookingPhotoFile(file);
      setBookingPhotoUrl(URL.createObjectURL(file));
      setBookingPhotoName(sample.label);
      setPhotoDiagnosis(null);
      setRequest("");
    } catch (error) {
      setAssistantError(
        error instanceof Error
          ? error.message
          : "Could not load the sample photo.",
      );
    }
  };

  const handleCreateTask = async () => {
    if (!assistantResponse?.ready_for_task_creation) return;

    const categoryName =
      assistantResponse.extracted_details.category_name?.toLowerCase() ?? "";
    const needsDropoff = requiresDropoff(categoryName);
    if (needsDropoff && !deliveryDestination.trim()) {
      setAssistantError("Add the drop-off area to continue.");
      return;
    }

    if (!pickupLocation) {
      setAssistantError("Please select your pickup location on the map.");
      return;
    }

    setTaskCreating(true);
    setAssistantError("");
    setCreatedTask(null);
    setHandoffCodeCopied(false);

    try {
      const result = await assistantApi.createTask({
        message: submittedRequest,
        language: profileLanguage,
        requested_date: assistantResponse.extracted_details.requested_date,
        window_start_time: assistantResponse.extracted_details.window_start_time,
        window_end_time: assistantResponse.extracted_details.window_end_time,
        conversation_id: conversationId,
        pickup_locality: pickupLocation.address.slice(0, 150),
        pickup_lat: pickupLocation.latitude,
        pickup_lng: pickupLocation.longitude,
        dropoff_locality: deliveryDestination.trim() || undefined,
      });

      if (!result.task) {
        throw new Error(
          "Task could not be created. Please check the task details.",
        );
      }

      setCreatedTask({
        id: result.task.id,
        status: result.task.status,
        startWorkCode: result.start_work_code ?? null,
        handoffCode: result.handoff_code ?? null,
        costTracking:
          (result.task.special_requirements.cost_tracking as
            CostEstimate | undefined) ??
          estimateCostFor(
            assistantResponse.extracted_details.category_name ??
              bookingServiceTitle,
          ),
      });
      setConversationId(null);
      await refreshTasks();
      setBookingStep(4);
    } catch (error) {
      setAssistantError(
        error instanceof Error ? error.message : "Unable to create task.",
      );
    } finally {
      setTaskCreating(false);
    }
  };

  const copyHandoffCode = async () => {
    if (!createdTask?.handoffCode || !navigator.clipboard) return;
    try {
      await navigator.clipboard.writeText(createdTask.handoffCode);
      setHandoffCodeCopied(true);
    } catch {
      setHandoffCodeCopied(false);
    }
  };

  const handleProviderReview = async (
    providerId: string,
    decision: "approved" | "rejected",
  ) => {
    setReviewingProviderId(providerId);
    setAdminProvidersError("");

    try {
      const result = await adminApi.reviewProvider(providerId, {
        decision,
      });

      setAdminProviders((currentProviders) =>
        currentProviders.map((provider) =>
          provider.provider_id === providerId
            ? {
                ...provider,
                verification_status: result.verification_status,
                reviewed_by: result.reviewed_by,
                reviewed_at: result.reviewed_at,
                review_notes: result.review_notes,
              }
            : provider,
        ),
      );
    } catch (error) {
      setAdminProvidersError(
        error instanceof Error ? error.message : "Unable to review provider.",
      );
    } finally {
      setReviewingProviderId(null);
    }
  };

  const handleTaskReview = async (
    taskId: string,
    decision: "approved" | "rejected",
  ) => {
    setReviewingTaskId(taskId);
    setAdminTasksError("");

    try {
      const result = await adminApi.reviewTask(taskId, {
        decision,
      });

      setAdminTasks((currentTasks) =>
        currentTasks.map((task) =>
          task.task_id === taskId ? { ...task, status: result.status } : task,
        ),
      );
    } catch (error) {
      setAdminTasksError(
        error instanceof Error ? error.message : "Unable to review task.",
      );
    } finally {
      setReviewingTaskId(null);
    }
  };

  const handleSaveProfile = async () => {
    const cleanedName = profileName.trim();

    if (!cleanedName) {
      setProfileError("Name cannot be empty.");
      setProfileMessage("");
      return;
    }

    setProfileSaving(true);
    setProfileError("");
    setProfileMessage("");

    try {
      const updatedUser = await authApi.updateProfile({
        name: cleanedName,
        preferred_language: "en",
      });

      setUser(updatedUser);
      setProfileMessage("Your profile has been updated successfully.");
    } catch (error) {
      setProfileError(
        error instanceof Error
          ? error.message
          : "Unable to update your profile.",
      );
    } finally {
      setProfileSaving(false);
    }
  };

  const handleMatchingRun = async () => {
    if (matchingLoading || !planningDate) return;

    setMatchingLoading(true);
    setMatchingError("");
    setMatchingRun(null);
    setMatchingDetails(null);

    try {
      const result = await matchingApi.run({
        planning_date: planningDate,
        local_search_seconds: 2,
      });

      setMatchingRun(result);

      const details = await matchingApi.getRun(result.run_id);
      setMatchingDetails(details);
    } catch (error) {
      setMatchingError(
        error instanceof Error
          ? error.message
          : "Unable to run intelligent matching.",
      );
    } finally {
      setMatchingLoading(false);
    }
  };

  if (checkingSession) {
    return (
      <div
        style={{
          minHeight: "100vh",
          display: "grid",
          placeItems: "center",
          color: "#557c68",
          fontFamily: "DM Sans, sans-serif",
          fontSize: 13,
        }}
      >
        Preparing your Fixora workspace...
      </div>
    );
  }

  if (!user) {
    if (!showLogin) {
      return (
        <PublicInfoLanding
          categories={serviceCategories}
          onLogin={() => setShowLogin(true)}
        />
      );
    }
    return (
      <AuthScreen
        onAuthenticated={handleAuthenticated}
        onBack={() => setShowLogin(false)}
        bookingPrompt={pendingBookingMessage}
      />
    );
  }

  if (user.role === "provider") {
    return <ProviderDashboard user={user} onLogout={handleLogout} />;
  }

  const firstName = user.name.trim().split(/\s+/)[0];
  const activeTaskCount = customerTasks.filter(
    (task) =>
      !["completed", "cancelled", "rejected"].includes(
        task.status.toLowerCase(),
      ),
  ).length;
  const completedTaskCount = customerTasks.filter(
    (task) => task.status.toLowerCase() === "completed",
  ).length;
  const searchQuery = serviceSearch.trim().toLowerCase();
  const searchTerms = searchQuery
    .split(/\s+/)
    .filter(
      (term) =>
        term.length > 2 &&
        !["need", "want", "please", "help", "book", "find", "service"].includes(
          term,
        ),
    );
  const matchesServiceSearch = (value: string) => {
    const normalized = value.toLowerCase();
    return (
      !searchQuery ||
      normalized.includes(searchQuery) ||
      searchTerms.some((term) => normalized.includes(term))
    );
  };
  const filteredQuickBookings = quickBookings.filter(({ title, detail }) =>
    matchesServiceSearch(`${title} ${detail}`),
  );
  const matchingServiceOptions = serviceCategories
    .flatMap((category) =>
      category.services.map((service) => ({
        ...service,
        categoryTitle: category.title,
      })),
    )
    .filter(
      (service) =>
        searchQuery &&
        matchesServiceSearch(
          `${service.categoryTitle} ${service.title} ${service.detail}`,
        ),
    )
    .slice(0, 6);
  const filteredServiceCategories = serviceCategories
    .map((category) => ({
      ...category,
      services: category.services.filter(({ title, detail }) =>
        matchesServiceSearch(`${category.title} ${title} ${detail}`),
      ),
    }))
    .filter((category) => category.services.length > 0);
  const serviceDateLabel = new Date(
    `${serviceDate}T12:00:00`,
  ).toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
  const serviceTimeLabel = new Date(
    `1970-01-01T${serviceTime}`,
  ).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });
  const bookingEstimate = estimateCostFor(bookingServiceTitle);
  const bookingGroupId =
    serviceCategories.find((category) =>
      category.services.some(
        (service) => service.title === bookingServiceTitle,
      ),
    )?.id ?? "home-fix";

  const initials = user.name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");

  const roleLabel = user.role.charAt(0).toUpperCase() + user.role.slice(1);

  const renderTaskRow = (task: CustomerTask) => (
    <div
      className="task-row"
      key={task.id}
      role="button"
      tabIndex={0}
      style={{ cursor: "pointer" }}
      onClick={() => setSelectedTask(task)}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          setSelectedTask(task);
        }
      }}
    >
      <div className="task-symbol">
        <ClipboardList size={18} />
      </div>

      <div className="task-details">
        <strong>{task.raw_text || "Assistance request"}</strong>
        <span>
          <MapPin size={12} style={{ verticalAlign: "middle" }} />{" "}
          {task.pickup_locality || "Pickup location not available"}
        </span>
        <span>
          <Clock3 size={12} style={{ verticalAlign: "middle" }} />{" "}
          {formatDate(task.window_start)}
        </span>
        {(() => {
          const cost = task.special_requirements.cost_tracking as
            CostEstimate | undefined;
          if (!cost) return null;
          return (
            <span className="task-cost-line">
              <strong>
                {cost.actual_total == null ? "Estimate" : "Final cost"}:
              </strong>{" "}
              {cost.actual_total == null
                ? `${formatRupees(cost.estimated_min)}–${formatRupees(cost.estimated_max)}`
                : formatRupees(cost.actual_total)}
            </span>
          );
        })()}
      </div>

      <span className={`status ${getStatusClass(task.status)}`}>
        {formatStatus(task.status)}
      </span>
    </div>
  );

  return (
    <div className="app-shell">
      {user.role === "admin" && <AdminSOSMonitor />} 
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">F</div>
          <div className="brand-name">Fixora</div>
        </div>

        <p className="nav-label">Workspace</p>

        <nav className="nav-list">
          {(user.role === "admin"
            ? adminNavigation
            : navigation.filter(
                ({ label }) => label !== "Matching" && label !== "Providers" && (label !== "My Receipts" || user.role === "customer"),
              )
          ).map(({ label, icon: Icon }) => {
            const target =
              label === "Home"
                ? "Overview"
                : label === "Book a service"
                  ? "Book"
                  : label;
            return (
              <button
                key={label}
                className={`nav-item ${activeNav === target ? "active" : ""}`}
                onClick={() => {
                  setActiveNav(target);
                  if (target === "Overview") setActiveMobileTab("home");
                  if (target === "Book") {
                    setActiveMobileTab("book");
                    setBookingStep(1);
                  }
                  if (target === "My Tasks") setActiveMobileTab("track");
                  if (target === "Settings") setActiveMobileTab("me");
                }}
              >
                <Icon className="nav-icon" size={18} />
                {label}
                {label === "My Tasks" && (
                  <span style={{ marginLeft: "auto", fontSize: 10 }}>
                    {customerTasks.length}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div style={{ marginTop: 30 }}>
          <p className="nav-label">Preferences</p>

          <button
            className={`nav-item ${activeNav === "Settings" ? "active" : ""}`}
            onClick={() => {
              setProfileMessage("");
              setProfileError("");
              setActiveNav("Settings");
            }}
          >
            <Settings className="nav-icon" size={18} />
            Settings
          </button>
        </div>

        {user.role !== "admin" && activeNav === "Overview" && (
          <div className="sidebar-bottom">
            <div className="help-card">
              <strong>Need a service?</strong>
              <p>
                Choose a service or describe a job that needs a little more
                detail.
              </p>

              <button
                className="help-link"
                onClick={() => setActiveNav("Overview")}
                style={{
                  border: 0,
                  background: "none",
                  padding: 0,
                  cursor: "pointer",
                }}
              >
                Browse services Ã¢â€ ’
              </button>
            </div>
          </div>
        )}
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace&nbsp; / &nbsp;
            <strong>
              {user.role !== "admin" && activeNav === "Overview"
                ? "Home"
                : activeNav === "Book"
                  ? "Book a service"
                  : activeNav}
            </strong>
          </div>

          <div className="topbar-right">
            
            <button className="icon-button" aria-label="Notifications">
              <Bell size={17} />
            </button>

            <div className="profile">
              <div className="avatar">{initials}</div>

              <div className="profile-info">
                <strong>{user.name}</strong>
                <span>{roleLabel} account</span>
              </div>
            </div>

            <button
              className="icon-button"
              aria-label="Sign out"
              title="Sign out"
              onClick={handleLogout}
            >
              <LogOut size={17} />
            </button>
          </div>
        </header>

        <div className="dashboard">
          {user.role === "customer" && activeNav === "Book" && (
            <section className="fixora-booking-page">
              <div className="fixora-booking-heading">
                <div>
                  <span className="marketplace-eyebrow">BOOK A FIX</span>
                  <h1>Let’s get it sorted.</h1>
                  <p>
                    Three short steps. Add details only if the assistant needs
                    them.
                  </p>
                </div>
                <span className="booking-step-count">
                  STEP {bookingStep} OF 4
                </span>
              </div>
              <div className="fixora-booking-stepper">
                {["Photo or service", "AI details", "Confirm request", "Choose provider"].map(
                  (label, index) => (
                    <button
                      key={label}
                      type="button"
                      className={
                        bookingStep === index + 1
                          ? "active"
                          : bookingStep > index + 1
                            ? "complete"
                            : ""
                      }
                      onClick={() => {
                        if (index === 0) setBookingStep(1);
                        if (index === 1 && assistantResponse) setBookingStep(2);
                        if (
                          index === 2 &&
                          assistantResponse?.ready_for_task_creation
                        )
                          setBookingStep(3);
                        if (index === 3 && createdTask)
                          setBookingStep(4);
                      }}
                    >
                      <span>{index + 1}</span>
                      {label}
                    </button>
                  ),
                )}
              </div>

              {bookingStep === 1 && (
                <div className="fixora-booking-card" id="booking-flow">
                  <div className="booking-method-picker">
                    <span className="marketplace-eyebrow">BOOK A SERVICE</span>
                    <h2>How would you like to tell us about your issue?</h2>
                    <p>Choose how you want Fixora to understand your request.</p>
                    <div className="booking-method-options" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))", gap: 14, margin: "18px 0 24px" }}>
                      <button type="button" className={bookingMethod === "photo" ? "booking-method-card active" : "booking-method-card"} style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 10, minHeight: 142, padding: "20px 16px", borderRadius: 18, textAlign: "center", cursor: "pointer", width: "100%", border: bookingMethod === "photo" ? "2px solid #8054e8" : "1.5px solid #c4aaf8", background: bookingMethod === "photo" ? "linear-gradient(145deg,#d9c8ff 0%,#f0eaff 58%,#faf7ff 100%)" : "linear-gradient(145deg,#eee6ff 0%,#f7f2ff 58%,#fff 100%)", boxShadow: bookingMethod === "photo" ? "0 8px 22px rgba(128,84,232,.22)" : "0 4px 14px rgba(128,84,232,.10)", color: "#38205f", transition: "all .2s ease" }} onClick={() => { setBookingMethod("photo"); setRequest(""); setPhotoDiagnosis(null); setPhotoDiagnosisEdit(""); setPhotoDiagnosisConfirmed(false); }}>
                        <Sparkles size={23} /><strong>AI Photo Diagnosis</strong><span>Upload or capture a photo and let AI inspect the issue.</span>
                      </button>
                      <button type="button" className={bookingMethod === "manual" ? "booking-method-card active" : "booking-method-card"} style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 10, minHeight: 142, padding: "20px 16px", borderRadius: 18, textAlign: "center", cursor: "pointer", width: "100%", border: bookingMethod === "manual" ? "2px solid #2685c5" : "1.5px solid #9bcbed", background: bookingMethod === "manual" ? "linear-gradient(145deg,#cceaff 0%,#e7f5ff 58%,#f8fcff 100%)" : "linear-gradient(145deg,#e1f2ff 0%,#f1f9ff 58%,#fff 100%)", boxShadow: bookingMethod === "manual" ? "0 8px 22px rgba(38,133,197,.20)" : "0 4px 14px rgba(38,133,197,.10)", color: "#17466a", transition: "all .2s ease" }} onClick={() => { setBookingMethod("manual"); setPhotoDiagnosis(null); setPhotoDiagnosisEdit(""); setPhotoDiagnosisConfirmed(false); }}>
                        <ClipboardList size={23} /><strong>Describe Manually</strong><span>Explain the problem in your own words. No photo needed.</span>
                      </button>
                      <button type="button" className={bookingMethod === "both" ? "booking-method-card active" : "booking-method-card"} style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 10, minHeight: 142, padding: "20px 16px", borderRadius: 18, textAlign: "center", cursor: "pointer", width: "100%", border: bookingMethod === "both" ? "2px solid #26996d" : "1.5px solid #9bd8bf", background: bookingMethod === "both" ? "linear-gradient(145deg,#c9f1df 0%,#e4f9ef 58%,#f8fffb 100%)" : "linear-gradient(145deg,#ddf6e9 0%,#effbf4 58%,#fff 100%)", boxShadow: bookingMethod === "both" ? "0 8px 22px rgba(38,153,109,.20)" : "0 4px 14px rgba(38,153,109,.10)", color: "#14583e", transition: "all .2s ease" }} onClick={() => { setBookingMethod("both"); setPhotoDiagnosis(null); setPhotoDiagnosisEdit(""); setPhotoDiagnosisConfirmed(false); }}>
                        <ReceiptText size={23} /><strong>Photo + Description</strong><span>Share a photo and extra details for better context.</span>
                      </button>
                    </div>
                  </div>
                  {bookingMethod && <>
                  <div className="booking-inline-schedule">
                    <h3>When do you need {bookingServiceTitle.toLowerCase()}?</h3>
                    <div className="service-slot-controls">
                      <label>
                        <span>Preferred date</span>
                        <input
                          type="date"
                          min={getLocalDateInputValue()}
                          value={serviceDate}
                          onChange={(event) => setServiceDate(event.target.value)}
                        />
                      </label>
                      <label>
                        <span>Arrival time</span>
                        <select
                          value={serviceTime}
                          onChange={(event) => setServiceTime(event.target.value)}
                        >
                          <option value="09:00">9:00 AM</option>
                          <option value="11:00">11:00 AM</option>
                          <option value="14:00">2:00 PM</option>
                          <option value="16:00">4:00 PM</option>
                          <option value="18:00">6:00 PM</option>
                        </select>
                      </label>
                    </div>
                  </div>

                  {(bookingMethod === "manual" || bookingMethod === "both") && (
                    <div className="fixora-booking-fields">
                      <p className="photo-service-context">
                        Add the details needed for {bookingServiceTitle.toLowerCase()}.
                      </p>
                      <ServiceSpecificFlow
                        groupId={bookingGroupId}
                        serviceTitle={bookingServiceTitle}
                        value={serviceFlowDetails}
                        onChange={updateServiceFlowDetails}
                      />
                    </div>
                  )}

                  {(bookingMethod === "manual" || bookingMethod === "both" || (bookingMethod === "photo" && photoDiagnosis && photoDiagnosis.confidence.toLowerCase() !== "high")) && (
                  <div className="booking-description-field" style={{ margin: "18px 0" }}>
                    <label htmlFor="booking-problem-description">
                      <strong>Describe your problem or requirement</strong>
                      <small style={{ display: "block", marginTop: 4, color: "#777" }}>
                        {bookingMethod === "manual" ? "Describe the issue so we can prepare your request." : "Add clarification because the photo result needs more detail."}
                      </small>
                    </label>
                    <textarea
                      id="booking-problem-description"
                      value={request}
                      onChange={(event) => { setRequest(event.target.value); setPhotoDiagnosisConfirmed(false); }}
                      placeholder="Add any extra details you want to share..."
                      rows={3}
                      style={{ width: "100%", marginTop: 8, resize: "vertical" }}
                    />
                  </div>
                  )}

                  {(bookingMethod === "photo" || bookingMethod === "both") && (
                  <div className="fixora-photo-drop">
                    <strong>{bookingMethod === "photo" ? "Add a photo for AI diagnosis" : "Add a photo with your description"}</strong>
                    <small>
                      Upload a photo, capture one with your camera, or use a relevant sample photo.
                      Do not upload IDs or private documents.
                    </small>
                    {bookingPhotoUrl ? (
                      <img src={bookingPhotoUrl} alt="Selected service issue" />
                    ) : getSamplePhotoForService(bookingServiceTitle) ? (
                      <img
                        src={getSamplePhotoForService(bookingServiceTitle)?.url || ""}
                        alt={`Sample fault photo for ${bookingServiceTitle}`}
                      />
                    ) : (
                      <div className="photo-empty-state" style={{ padding: 24, textAlign: "center" }}>
                        <Sparkles size={28} />
                        <p>No sample image for this service. You can upload or capture your own photo.</p>
                      </div>
                    )}
                    {bookingPhotoName && <strong>{bookingPhotoName}</strong>}
                    <div className="photo-action-row" style={{ display: "flex", flexWrap: "wrap", gap: 10, justifyContent: "center", marginTop: 12 }}>
                      <label htmlFor="booking-photo-upload" className="sample-photo-button" style={{ cursor: "pointer" }}>
                        Upload photo
                      </label>
                      <input
                        id="booking-photo-upload"
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        style={{ display: "none" }}
                        onChange={(event) => {
                          const file = event.currentTarget.files?.[0];
                          if (!file) return;
                          if (bookingPhotoUrl) URL.revokeObjectURL(bookingPhotoUrl);
                          setBookingPhotoUrl(URL.createObjectURL(file));
                          setBookingPhotoFile(file);
                          setBookingPhotoName(file.name);
                          setPhotoDiagnosis(null);
                          setPhotoDiagnosisEdit("");
                          setPhotoDiagnosisConfirmed(false);
                          setAssistantError("");
                          event.currentTarget.value = "";
                        }}
                      />
                      <label htmlFor="booking-photo-capture" className="sample-photo-button" style={{ cursor: "pointer" }}>
                        Capture photo
                      </label>
                      <input
                        id="booking-photo-capture"
                        type="file"
                        accept="image/*"
                        capture="environment"
                        style={{ display: "none" }}
                        onChange={(event) => {
                          const file = event.currentTarget.files?.[0];
                          if (!file) return;
                          if (bookingPhotoUrl) URL.revokeObjectURL(bookingPhotoUrl);
                          setBookingPhotoUrl(URL.createObjectURL(file));
                          setBookingPhotoFile(file);
                          setBookingPhotoName(file.name);
                          setPhotoDiagnosis(null);
                          setPhotoDiagnosisEdit("");
                          setPhotoDiagnosisConfirmed(false);
                          setAssistantError("");
                          event.currentTarget.value = "";
                        }}
                      />
                      {getSamplePhotoForService(bookingServiceTitle) && (
                        <button
                          type="button"
                          className="sample-photo-button"
                          onClick={() => void loadSamplePhoto()}
                        >
                          Use sample photo
                        </button>
                      )}
                    </div>
                    {bookingPhotoFile && (
                      <button
                        className="photo-diagnose-button"
                        type="button"
                        disabled={photoDiagnosisLoading}
                        onClick={() => void diagnoseSelectedPhoto()}
                      >
                        {photoDiagnosisLoading ? "Analyzing photo…" : photoDiagnosis ? "Analyze again" : "Analyze photo"}
                      </button>
                    )}
                  </div>
                  )}

                  {(bookingMethod === "photo" || bookingMethod === "both") && photoDiagnosis && (<>

                    <div className="photo-diagnosis-result" style={{ background: "linear-gradient(135deg, #f4efff 0%, #eef8ff 100%)", border: "1px solid #c9b8f4", borderLeft: "5px solid #8064d8", borderRadius: 16, padding: 18, boxShadow: "0 8px 24px rgba(87, 62, 145, 0.10)" }}>
                      <span>AI photo check · {photoDiagnosis.confidence} confidence</span>
                      <label style={{ display: "grid", gap: 7, margin: "12px 0", color: "#43345f", fontWeight: 650 }}>
                        Edit AI diagnosis (optional)
                        <textarea
                          value={photoDiagnosisEdit}
                          onChange={(event) => {
                            setPhotoDiagnosisEdit(event.target.value);
                            setPhotoDiagnosisConfirmed(false);
                          }}
                          rows={3}
                          style={{ width: "100%", boxSizing: "border-box", border: "1px solid #c9b8f4", borderRadius: 12, padding: "11px 13px", background: "#fff", color: "#29223b", font: "inherit", resize: "vertical" }}
                          aria-label="Edit AI diagnosis"
                        />
                      </label>
                      <strong>
                        Estimated service price: {formatRupees(photoDiagnosis.cost_estimate.estimated_min)}
                        {photoDiagnosis.cost_estimate.estimated_min !== photoDiagnosis.cost_estimate.estimated_max
                          ? `–${formatRupees(photoDiagnosis.cost_estimate.estimated_max)}`
                          : ""}
                      </strong>
                      {photoDiagnosis.safety_note && <small>{photoDiagnosis.safety_note}</small>}
                      {photoDiagnosis.confidence.toLowerCase() === "low" ? (
                        <small>We could not identify the issue reliably. Please describe it below.</small>
                      ) : (
                        <div style={{ marginTop: 12 }}>
                          <small>
                            {photoDiagnosis.confidence.toLowerCase() === "medium"
                              ? "Possible issue detected. Add clarification in the description, then confirm."
                              : "Review or edit the suggested diagnosis above, then confirm."}
                          </small>
                          <button
                            type="button"
                            className="secondary-button"
                            disabled={!photoDiagnosisEdit.trim() || (photoDiagnosis.confidence.toLowerCase() === "medium" && !request.trim())}
                            onClick={() => {
                              setPhotoDiagnosisConfirmed(true);
                              setAssistantError("");
                            }}
                          >
                            {photoDiagnosisConfirmed ? "Diagnosis confirmed" : "Confirm this finding"}
                          </button>
                        </div>
                      )}
                    </div>
                    {bookingPhotoUrl && (
                      <BeforeAfterSlider
                        beforeImage={bookingPhotoUrl}
                        title={bookingServiceTitle}
                        resolutionSummary="Illustrative preview only. Actual repair results depend on the service provider."
                      />
                    )}
                    </>
                  )}

                      <div className="booking-location-section">
                        <h3>Where should the provider arrive?</h3>
                        <p>Select your location using GPS or enter your address.</p>
                        <LocationPicker
                          onLocationSelect={setPickupLocation}
                          initialAddress={assistantResponse?.extracted_details.pickup_locality}
                        />
                        {pickupLocation && <p className="assistant-status">Location selected: {pickupLocation.address}</p>}
                      </div>
                  {assistantError && <p className="assistant-error" role="alert">{assistantError}</p>}

                  <button
                    type="button"
                    className="primary-button"
                    disabled={
                      !bookingMethod ||
                      !serviceDate ||
                      !serviceTime ||
                      !pickupLocation ||
                      ((bookingMethod === "manual" || bookingMethod === "both") && !request.trim()) ||
                      ((bookingMethod === "photo" || bookingMethod === "both") && (!bookingPhotoFile || !photoDiagnosis || (photoDiagnosis.confidence.toLowerCase() === "low" && !request.trim()))) ||
                      ((bookingMethod === "photo" || bookingMethod === "both") && photoDiagnosis !== null && photoDiagnosis.confidence.toLowerCase() !== "low" && !photoDiagnosisConfirmed) ||
                      assistantLoading ||
                      photoDiagnosisLoading
                    }
                    onClick={() =>
                      startBookingDiagnosis(
                        bookingServiceTitle,
                        bookingMethod === "photo"
                          ? `Customer-approved photo diagnosis: ${photoDiagnosisEdit.trim() || photoDiagnosis?.diagnosis || ""}. Customer clarification: ${request.trim()}`
                          : photoDiagnosis?.confidence.toLowerCase() === "medium"
                            ? `Photo suggests: ${photoDiagnosisEdit.trim() || photoDiagnosis.diagnosis}. Customer description: ${request.trim()}`
                            : request.trim()
                      )
                    }
                  >
                    Next <ArrowUpRight size={15} />
                  </button>
                  </>}
                </div>
              )}

              {bookingStep === 2 && (
                <div className="fixora-booking-card booking-ai-card">
                  <div className="booking-ai-mark">
                    <Sparkles size={21} />
                  </div>
                  <div>
                    <span className="marketplace-eyebrow">
                      REQUEST ASSISTANT
                    </span>
                    <h2>Preparing your service details</h2>
                    <p>
                      The assistant uses your chosen service and short
                      description to identify what’s needed.
                    </p>
                  </div>
                  {assistantLoading && (
                    <p className="assistant-status">Checking your request…</p>
                  )}
                  {assistantError && (
                    <p className="assistant-error" role="alert">
                      {assistantError}
                    </p>
                  )}
                  {assistantResponse && (
                    <div className="booking-summary-grid">
                      <div>
                        <span>Service</span>
                        <strong>
                          {assistantResponse.extracted_details.category_name ||
                            selectedServiceTitle ||
                            bookingServiceTitle}
                        </strong>
                      </div>
                      <div>
                        <span>Date</span>
                        <strong>
                          {assistantResponse.extracted_details.requested_date ||
                            serviceDateLabel}
                        </strong>
                      </div>
                      <div>
                        <span>Provider arrival</span>
                        <strong>
                          {assistantResponse.extracted_details
                            .window_start_time || serviceTimeLabel}
                        </strong>
                      </div>
                      <div>
                        <span>Finish time</span>
                        <strong>
                          {assistantResponse.extracted_details.duration_min
                            ? `About ${assistantResponse.extracted_details.duration_min} minutes`
                            : "Flexible"}
                        </strong>
                      </div>
                      <div>
                        <span>Typical estimate</span>
                        <strong>
                          {formatRupees(bookingEstimate.estimated_min)}–
                          {formatRupees(bookingEstimate.estimated_max)}
                        </strong>
                      </div>
                    </div>
                  )}
                  {assistantResponse?.clarification_question && (
                    <div className="booking-clarification">
                      <p>{assistantResponse.clarification_question}</p>
                      <input
                        value={request}
                        onChange={(event) => { setRequest(event.target.value); setPhotoDiagnosisConfirmed(false); }}
                        placeholder="Add the missing detail"
                      />
                      <button
                        type="button"
                        className="primary-button"
                        disabled={!request.trim() || assistantLoading}
                        onClick={() => void handleRequest(request, false)}
                      >
                        Continue
                      </button>
                    </div>
                  )}
                  {assistantResponse?.ready_for_task_creation && (
                    <button
                      type="button"
                      className="primary-button"
                      onClick={() => setBookingStep(3)}
                    >
                      Continue to location <ArrowUpRight size={15} />
                    </button>
                  )}
                  {!assistantResponse && !assistantLoading && (
                    <button
                      type="button"
                      className="secondary-button"
                      onClick={() => startBookingDiagnosis()}
                    >
                      Try again
                    </button>
                  )}
                </div>
              )}

              {bookingStep === 3 && (
                <div className="fixora-booking-card booking-confirm-card">
                  {createdTask ? (
                    <div className="booking-success">
                      <CheckCircle2 size={21} />
                      <div>
                        <strong>Request sent</strong>
                        <p>
                          Fixora will update you when a provider is matched.
                        </p>

                        {createdTask.startWorkCode && (
                          <div className="customer-otp-card">
                            <span>4-digit work-start OTP</span>
                            <strong>{createdTask.startWorkCode}</strong>
                            <small>
                              Share this code with your verified provider in
                              person only when they arrive. It is required to
                              start work.
                            </small>
                          </div>
                        )}

                        {createdTask.handoffCode && (
                          <div className="customer-handoff-code">
                            <span>8-digit recipient delivery code</span>
                            <strong>{createdTask.handoffCode}</strong>
                            <button
                              type="button"
                              onClick={() => void copyHandoffCode()}
                            >
                              {handoffCodeCopied ? "Code copied" : "Copy code"}
                            </button>
                            <small>
                              Give this to the recipient. They provide it only
                              after receiving the sealed document.
                            </small>
                          </div>
                        )}

                        <p className="booking-cost-final">
                          Estimated range:{" "}
                          {formatRupees(
                            createdTask.costTracking?.estimated_min ??
                              bookingEstimate.estimated_min,
                          )}
                          –
                          {formatRupees(
                            createdTask.costTracking?.estimated_max ??
                              bookingEstimate.estimated_max,
                          )}{" "}
                          · no payment collected
                        </p>

                        {/* Ã¢­ PRICE LOCK CARD Ã¢â‚¬” the standout moment */}
                        <BookingPriceLock taskId={createdTask.id} />

                        <button
                          className="text-link"
                          type="button"
                          onClick={() => setActiveNav("My Tasks")}
                        >
                          Track this request <ArrowUpRight size={13} />
                        </button>
                      </div>
                    </div>
                  ) : (
                    <>
                      <div>
                        <span className="marketplace-eyebrow">FINAL STEP</span>
                        <h2>Where should the provider arrive?</h2>
                        <p>
                          We’ll use this pickup point to check availability and
                          travel distance.
                        </p>
                      </div>

                      <div className="booking-cost-estimate">
                        <span>Estimated cost range</span>
                        <strong>
                          {formatRupees(bookingEstimate.estimated_min)}–
                          {formatRupees(bookingEstimate.estimated_max)}
                        </strong>
                        <small>
                          Indicative only. Confirm the provider’s agreed quote
                          before work begins; Fixora does not collect payment
                          here.
                        </small>
                      </div>

                      <p className="booking-payment-note">
                        <ShieldCheck size={15} /> No payment is collected here.
                        Confirm the provider’s quote before work begins.
                      </p>

                      {pickupLocation && (
                        <button
                          className="primary-button"
                          type="button"
                          disabled={taskCreating}
                          onClick={() => void handleCreateTask()}
                        >
                          {taskCreating
                            ? "Sending request…"
                            : "Confirm request"}
                        </button>
                      )}
                    </>
                  )}
                </div>
              )}

              {bookingStep === 4 && createdTask && (
                <section className="fixora-booking-card provider-step-panel">
                  <div className="provider-step-heading">
                    <span className="marketplace-eyebrow">STEP 4 · FIXORA MATCH</span>
                    <h2>Choose your provider</h2>
                    <p>Compare available verified professionals. Your selected provider gets the request and has 10 minutes to respond.</p>
                  </div>

                  {customerBookings.some((b) => b.task_id === createdTask.id && b.status === "waiting_customer_choice") ? (
                    <div className="provider-choice-grid provider-step-grid">
                      {customerBookings
                        .filter((b) => b.task_id === createdTask.id && b.status === "waiting_customer_choice")
                        .sort((a, b) => b.match_score - a.match_score)
                        .map((booking) => (
                          <article className="provider-choice-card provider-step-card" key={booking.booking_id}>
                            <div className="provider-choice-avatar">
                              {booking.provider_name.trim().slice(0, 1).toUpperCase()}
                            </div>
                            <div className="provider-choice-copy">
                              <span className="provider-choice-service">{booking.category_name}</span>
                              <h4>{booking.provider_name}</h4>
                              <p className="provider-rating-line">
                                <span aria-label="Rating">{String.fromCharCode(9733)}</span> {booking.provider_rating == null ? "New provider" : `${booking.provider_rating.toFixed(1)} rating`}
                                {" · "}
                                {booking.distance_km == null ? "Nearby" : `${booking.distance_km.toFixed(1)} km away`}
                              </p>
                              <p className="provider-choice-price">
                                Estimated price · ₹{booking.cost_tracking.estimated_min}–₹{booking.cost_tracking.estimated_max}
                              </p>
                            </div>
                            <button
                              type="button"
                              className="primary-button provider-step-button"
                              disabled={selectingProviderId !== null}
                              onClick={() => void selectRecommendedProvider(booking)}
                            >
                              {selectingProviderId === booking.booking_id ? "Sending..." : "Choose provider"}
                            </button>
                          </article>
                        ))}
                    </div>
                  ) : customerBookings.some((b) => b.task_id === createdTask.id && b.status === "proposed") ? (
                    <div className="provider-choice-pending" role="status">
                      Your selected provider has received the request and has up to 10 minutes to respond.
                    </div>
                  ) : createdTask.status === "pending_review" ? (
                    <div className="provider-choice-pending" role="status">
                      Your private delivery request is being reviewed before provider matching.
                    </div>
                  ) : (
                    <div className="provider-choice-pending" role="status">
                      <strong>Finding available providers…</strong>
                      <p>We’ll show verified providers here as soon as matching is ready.</p>
                      <button type="button" className="secondary-button" onClick={() => void refreshTasks()} disabled={tasksLoading}>
                        {tasksLoading ? "Refreshing..." : "Refresh providers"}
                      </button>
                    </div>
                  )}

                  {providerSelectionNotice && <p className="assistant-status" role="status">{providerSelectionNotice}</p>}
                  {providerSelectionError && <p className="assistant-error" role="alert">{providerSelectionError}</p>}

                  <div className="provider-step-footer">
                    <span>Request created · No payment collected</span>
                    <button type="button" className="text-link" onClick={() => setActiveNav("My Tasks")}>
                      Track request
                    </button>
                  </div>
                </section>
              )}
            </section>
          )}
          {user.role === "admin" && activeNav === "SOS Alerts" && <AdminSOSPanel />}

          {user.role === "admin" && activeNav === "Overview" && (
            <section className="admin-overview">
              <div className="welcome-row">
                <div>
                  <div className="eyebrow">ADMINISTRATION</div>
                  <h1>Platform Overview</h1>
                  <p>Monitor platform activity and manage Fixora operations.</p>
                </div>
              </div>

              {adminLoading && (
                <div className="panel">Loading platform statistics...</div>
              )}

              {adminError && (
                <div className="panel">
                  <p>{adminError}</p>
                  <button
                    className="secondary-button"
                    onClick={() => window.location.reload()}
                  >
                    Retry
                  </button>
                </div>
              )}

              {!adminLoading && !adminError && adminDashboard && (
                <>
                  <div className="stats-grid">
                    <div className="stat-card">
                      <span>Total Users</span>
                      <h2>{adminDashboard.users.total}</h2>
                      <p>
                        {adminDashboard.users.customers} customers ·{" "}
                        {adminDashboard.users.providers} providers
                      </p>
                    </div>

                    <div className="stat-card">
                      <span>Total Providers</span>
                      <h2>{adminDashboard.providers.total}</h2>
                      <p>
                        {adminDashboard.providers.verification.pending} pending
                        verification
                      </p>
                    </div>

                    <div className="stat-card">
                      <span>Total Tasks</span>
                      <h2>{adminDashboard.tasks.total}</h2>
                      <p>{adminDashboard.tasks.status.completed} completed</p>
                    </div>

                    <div className="stat-card">
                      <span>Total Bookings</span>
                      <h2>{adminDashboard.bookings.total}</h2>
                      <p>Platform booking records</p>
                    </div>
                  </div>

                  <section className="panel">
                    <div className="panel-heading">
                      <div>
                        <h3>Task Status</h3>
                        <p>Current distribution of platform tasks.</p>
                      </div>
                    </div>

                    <div className="stats-grid">
                      {Object.entries(adminDashboard.tasks.status).map(
                        ([status, count]) => (
                          <div className="stat-card" key={status}>
                            <span>{formatStatus(status)}</span>
                            <h2>{count}</h2>
                          </div>
                        ),
                      )}
                    </div>
                  </section>
                </>
              )}
            </section>
          )}
          {user.role === "admin" && activeNav === "Users" && (
            <section className="panel admin-users-panel">
              <div className="panel-heading">
                <div>
                  <h3>User Management</h3>
                  <p>View and manage registered platform users.</p>
                </div>
                <Users size={22} color="#557c68" />
              </div>

              <div className="admin-users-toolbar">
                <input
                  type="search"
                  className="admin-users-search"
                  placeholder="Search by name or email..."
                  value={adminUsersSearch}
                  onChange={(event) => {
                    setAdminUsersSearch(event.target.value);
                    setAdminUsersOffset(0);
                  }}
                />

                <select
                  className="admin-users-role-filter"
                  value={adminUsersRole}
                  onChange={(event) => {
                    setAdminUsersRole(
                      event.target.value as AdminUsersQuery["role"] | "",
                    );
                    setAdminUsersOffset(0);
                  }}
                >
                  <option value="">All Roles</option>
                  <option value="customer">Customer</option>
                  <option value="provider">Provider</option>
                  <option value="admin">Admin</option>
                </select>
              </div>

              {adminUsersLoading && <p>Loading users...</p>}

              {adminUsersError && (
                <p className="error-message">{adminUsersError}</p>
              )}

              {!adminUsersLoading && !adminUsersError && (
                <>
                  <div className="admin-users-table-wrapper">
                    <table className="admin-users-table">
                      <thead>
                        <tr>
                          <th>Name</th>
                          <th>Email</th>
                          <th>Role</th>
                          <th>Language</th>
                          <th>Locality</th>
                          <th>Joined</th>
                        </tr>
                      </thead>
                      <tbody>
                        {adminUsers.length === 0 ? (
                          <tr>
                            <td colSpan={6}>No users found.</td>
                          </tr>
                        ) : (
                          adminUsers.map((adminUser) => (
                            <tr key={adminUser.id}>
                              <td>{adminUser.name}</td>
                              <td>{adminUser.email}</td>
                              <td>{formatStatus(adminUser.role)}</td>
                              <td>
                                {adminUser.preferred_language.toUpperCase()}
                              </td>
                              <td>{adminUser.locality || "Ã¢â‚¬”"}</td>
                              <td>
                                {new Date(
                                  adminUser.created_at,
                                ).toLocaleDateString()}
                              </td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>

                  <div className="admin-users-pagination">
                    <span>
                      Showing {adminUsersTotal === 0 ? 0 : adminUsersOffset + 1}
                      {"–"}
                      {Math.min(
                        adminUsersOffset + adminUsers.length,
                        adminUsersTotal,
                      )}{" "}
                      of {adminUsersTotal} users
                    </span>

                    <div>
                      <button
                        className="secondary-button"
                        disabled={adminUsersOffset === 0}
                        onClick={() =>
                          setAdminUsersOffset(
                            Math.max(0, adminUsersOffset - adminUsersLimit),
                          )
                        }
                      >
                        Previous
                      </button>

                      <button
                        className="secondary-button"
                        disabled={
                          adminUsersOffset + adminUsersLimit >= adminUsersTotal
                        }
                        onClick={() =>
                          setAdminUsersOffset(
                            adminUsersOffset + adminUsersLimit,
                          )
                        }
                      >
                        Next
                      </button>
                    </div>
                  </div>
                </>
              )}
            </section>
          )}
          {user.role === "admin" && activeNav === "Reports & Analytics" && (
            <section className="admin-analytics-panel">
              <div className="panel-heading">
                <div>
                  <h3>Reports & Analytics</h3>
                  <p>
                    Monitor matching performance, task allocation and
                    optimization efficiency.
                  </p>
                </div>
                <Activity size={22} color="#557c68" />
              </div>

              {adminLoading && (
                <p className="assistant-status">Loading analytics...</p>
              )}

              {adminError && <p className="assistant-error">{adminError}</p>}

              {!adminLoading && !adminError && adminAnalytics && (
                <>
                  <div className="admin-analytics-metrics">
                    <div className="admin-analytics-card">
                      <span>Total matching runs</span>
                      <h2>{adminAnalytics.matching.total_runs}</h2>
                      <p>Optimization executions</p>
                    </div>

                    <div className="admin-analytics-card">
                      <span>Tasks evaluated</span>
                      <h2>{adminAnalytics.matching.total_tasks_evaluated}</h2>
                      <p>Total tasks processed</p>
                    </div>

                    <div className="admin-analytics-card">
                      <span>Assignment rate</span>
                      <h2>
                        {(
                          adminAnalytics.matching.overall_assignment_rate * 100
                        ).toFixed(1)}
                        %
                      </h2>
                      <p>Overall allocation performance</p>
                    </div>

                    <div className="admin-analytics-card">
                      <span>Average runtime</span>
                      <h2>
                        {adminAnalytics.matching.average_runtime_ms.toFixed(2)}{" "}
                        ms
                      </h2>
                      <p>Per optimization run</p>
                    </div>
                  </div>

                  <div className="admin-analytics-grid">
                    <div className="admin-analytics-card">
                      <h3>Task Allocation</h3>
                      <p className="admin-analytics-description">
                        Distribution of assigned and unassigned tasks.
                      </p>

                      <div className="admin-analytics-stat">
                        <span>Assigned tasks</span>
                        <strong>
                          {adminAnalytics.matching.assigned_tasks}
                        </strong>
                      </div>

                      <div className="admin-analytics-bar">
                        <div
                          className="admin-analytics-bar-fill assigned"
                          style={{
                            width: `${
                              adminAnalytics.matching.total_tasks_evaluated > 0
                                ? (adminAnalytics.matching.assigned_tasks /
                                    adminAnalytics.matching
                                      .total_tasks_evaluated) *
                                  100
                                : 0
                            }%`,
                          }}
                        />
                      </div>

                      <div className="admin-analytics-stat">
                        <span>Unassigned tasks</span>
                        <strong>
                          {adminAnalytics.matching.unassigned_tasks}
                        </strong>
                      </div>

                      <div className="admin-analytics-bar">
                        <div
                          className="admin-analytics-bar-fill unassigned"
                          style={{
                            width: `${
                              adminAnalytics.matching.total_tasks_evaluated > 0
                                ? (adminAnalytics.matching.unassigned_tasks /
                                    adminAnalytics.matching
                                      .total_tasks_evaluated) *
                                  100
                                : 0
                            }%`,
                          }}
                        />
                      </div>
                    </div>

                    <div className="admin-analytics-card">
                      <h3>Matching Run Performance</h3>
                      <p className="admin-analytics-description">
                        Successful and empty optimization runs.
                      </p>

                      <div className="admin-analytics-stat">
                        <span>Non-empty runs</span>
                        <strong>
                          {adminAnalytics.matching.non_empty_runs}
                        </strong>
                      </div>

                      <div className="admin-analytics-bar">
                        <div
                          className="admin-analytics-bar-fill assigned"
                          style={{
                            width: `${
                              adminAnalytics.matching.total_runs > 0
                                ? (adminAnalytics.matching.non_empty_runs /
                                    adminAnalytics.matching.total_runs) *
                                  100
                                : 0
                            }%`,
                          }}
                        />
                      </div>

                      <div className="admin-analytics-stat">
                        <span>Empty runs</span>
                        <strong>{adminAnalytics.matching.empty_runs}</strong>
                      </div>

                      <div className="admin-analytics-bar">
                        <div
                          className="admin-analytics-bar-fill unassigned"
                          style={{
                            width: `${
                              adminAnalytics.matching.total_runs > 0
                                ? (adminAnalytics.matching.empty_runs /
                                    adminAnalytics.matching.total_runs) *
                                  100
                                : 0
                            }%`,
                          }}
                        />
                      </div>
                    </div>
                  </div>

                  <div className="admin-analytics-card admin-analytics-travel">
                    <h3>Travel Efficiency</h3>
                    <h2>
                      {adminAnalytics.matching.average_travel_minutes_per_non_empty_run.toFixed(
                        2,
                      )}{" "}
                      min
                    </h2>
                    <p>Average travel time per non-empty optimization run.</p>
                  </div>

                  <div className="admin-analytics-card admin-algorithm-breakdown">
                    <h3>Algorithm Performance</h3>
                    <p className="admin-analytics-description">
                      Compare task allocation performance across algorithms.
                    </p>

                    {Object.entries(adminAnalytics.matching.algorithm_breakdown)
                      .length === 0 ? (
                      <p className="assistant-status">
                        No algorithm performance data available.
                      </p>
                    ) : (
                      <div className="admin-analytics-table-wrapper">
                        <table className="admin-analytics-table">
                          <thead>
                            <tr>
                              <th>Algorithm</th>
                              <th>Runs</th>
                              <th>Tasks</th>
                              <th>Assigned</th>
                              <th>Unassigned</th>
                              <th>Assignment Rate</th>
                            </tr>
                          </thead>

                          <tbody>
                            {Object.entries(
                              adminAnalytics.matching.algorithm_breakdown,
                            ).map(([algorithm, summary]) => (
                              <tr key={algorithm}>
                                <td>
                                  <strong>{algorithm}</strong>
                                </td>
                                <td>{summary.runs}</td>
                                <td>{summary.total_tasks}</td>
                                <td>{summary.assigned_tasks}</td>
                                <td>{summary.unassigned_tasks}</td>
                                <td>
                                  {(summary.assignment_rate * 100).toFixed(1)}%
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                </>
              )}
            </section>
          )}
          {user.role === "admin" && activeNav === "Providers" && (
            <section className="panel admin-providers-panel">
              <div className="panel-heading">
                <div>
                  <h3>Provider Management</h3>
                  <p>Review applications and manage service providers.</p>
                </div>
                <Users size={22} color="#557c68" />
              </div>

              <div className="admin-providers-toolbar">
                <input
                  type="search"
                  className="admin-providers-search"
                  placeholder="Search by name or email..."
                  value={adminProvidersSearch}
                  onChange={(event) => {
                    setAdminProvidersSearch(event.target.value);
                    setAdminProvidersOffset(0);
                  }}
                />

                <select
                  className="admin-providers-status-filter"
                  value={adminProvidersStatus}
                  onChange={(event) => {
                    setAdminProvidersStatus(
                      event.target.value as
                        AdminProvidersQuery["verification_status"] | "",
                    );
                    setAdminProvidersOffset(0);
                  }}
                >
                  <option value="">All Statuses</option>
                  <option value="pending">Pending</option>
                  <option value="approved">Approved</option>
                  <option value="rejected">Rejected</option>
                </select>
              </div>

              {adminProvidersLoading && <p>Loading providers...</p>}

              {adminProvidersError && (
                <p className="error-message">{adminProvidersError}</p>
              )}

              {!adminProvidersLoading && !adminProvidersError && (
                <>
                  <div className="admin-providers-table-wrapper">
                    <table className="admin-providers-table">
                      <thead>
                        <tr>
                          <th>Provider</th>
                          <th>Email</th>
                          <th>Locality</th>
                          <th>Rating</th>
                          <th>Status</th>
                          <th>Joined</th>
                          <th>Actions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {adminProviders.length === 0 ? (
                          <tr>
                            <td colSpan={7}>No providers found.</td>
                          </tr>
                        ) : (
                          adminProviders.map((provider) => (
                            <tr key={provider.provider_id}>
                              <td>{provider.name}</td>
                              <td>{provider.email}</td>
                              <td>{provider.locality || "Ã¢â‚¬”"}</td>
                              <td>
                                {provider.average_rating !== null
                                  ? `${provider.average_rating.toFixed(1)} (${provider.rating_count})`
                                  : "No ratings"}
                              </td>
                              <td>
                                <span
                                  className={`status ${provider.verification_status}`}
                                >
                                  {formatStatus(provider.verification_status)}
                                </span>
                              </td>
                              <td>
                                {new Date(
                                  provider.created_at,
                                ).toLocaleDateString()}
                              </td>
                              <td>
                                {provider.verification_status === "pending" ? (
                                  <div className="admin-provider-actions">
                                    <button
                                      className="primary-button"
                                      disabled={
                                        reviewingProviderId ===
                                        provider.provider_id
                                      }
                                      onClick={() =>
                                        void handleProviderReview(
                                          provider.provider_id,
                                          "approved",
                                        )
                                      }
                                    >
                                      {reviewingProviderId ===
                                      provider.provider_id
                                        ? "Please wait..."
                                        : "Approve"}
                                    </button>

                                    <button
                                      className="secondary-button"
                                      disabled={
                                        reviewingProviderId ===
                                        provider.provider_id
                                      }
                                      onClick={() =>
                                        void handleProviderReview(
                                          provider.provider_id,
                                          "rejected",
                                        )
                                      }
                                    >
                                      Reject
                                    </button>
                                  </div>
                                ) : (
                                  "Ã¢â‚¬”"
                                )}
                              </td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>

                  <div className="admin-providers-pagination">
                    <span>
                      Showing{" "}
                      {adminProvidersTotal === 0 ? 0 : adminProvidersOffset + 1}
                      {"–"}
                      {Math.min(
                        adminProvidersOffset + adminProviders.length,
                        adminProvidersTotal,
                      )}{" "}
                      of {adminProvidersTotal} providers
                    </span>

                    <div>
                      <button
                        className="secondary-button"
                        disabled={adminProvidersOffset === 0}
                        onClick={() =>
                          setAdminProvidersOffset(
                            Math.max(
                              0,
                              adminProvidersOffset - adminProvidersLimit,
                            ),
                          )
                        }
                      >
                        Previous
                      </button>

                      <button
                        className="secondary-button"
                        disabled={
                          adminProvidersOffset + adminProvidersLimit >=
                          adminProvidersTotal
                        }
                        onClick={() =>
                          setAdminProvidersOffset(
                            adminProvidersOffset + adminProvidersLimit,
                          )
                        }
                      >
                        Next
                      </button>
                    </div>
                  </div>
                </>
              )}
            </section>
          )}
          {user.role === "admin" && activeNav === "Tasks" && (
            <section className="panel admin-tasks-panel">
              <div className="panel-heading">
                <div>
                  <h3>Task Management</h3>
                  <p>Review, monitor and manage platform tasks.</p>
                </div>
                <ClipboardList size={22} color="#557c68" />
              </div>

              <div className="admin-tasks-toolbar">
                <input
                  type="search"
                  className="admin-tasks-search"
                  placeholder="Search tasks or customers..."
                  value={adminTasksSearch}
                  onChange={(event) => {
                    setAdminTasksSearch(event.target.value);
                    setAdminTasksOffset(0);
                  }}
                />

                <select
                  className="admin-tasks-status-filter"
                  value={adminTasksStatus}
                  onChange={(event) => {
                    setAdminTasksStatus(
                      event.target.value as AdminTasksQuery["status"] | "",
                    );
                    setAdminTasksOffset(0);
                  }}
                >
                  <option value="">All Statuses</option>
                  <option value="pending_review">Pending Review</option>
                  <option value="pending">Pending</option>
                  <option value="matched">Matched</option>
                  <option value="completed">Completed</option>
                  <option value="rejected">Rejected</option>
                </select>
              </div>

              {adminTasksLoading && <p>Loading tasks...</p>}

              {adminTasksError && (
                <p className="error-message">{adminTasksError}</p>
              )}

              {!adminTasksLoading && !adminTasksError && (
                <>
                  <div className="admin-tasks-table-wrapper">
                    <table className="admin-tasks-table">
                      <thead>
                        <tr>
                          <th>Task</th>
                          <th>Customer</th>
                          <th>Category</th>
                          <th>Pickup</th>
                          <th>Schedule</th>
                          <th>Status</th>
                          <th>Provider dispatch</th>
                          <th>Actions</th>
                        </tr>
                      </thead>

                      <tbody>
                        {adminTasks.length === 0 ? (
                          <tr>
                            <td colSpan={8}>No tasks found.</td>
                          </tr>
                        ) : (
                          adminTasks.map((task) => (
                            <tr key={task.task_id}>
                              <td>
                                <strong>{task.description}</strong>
                                <span className="admin-task-duration">
                                  {task.duration_min} min
                                </span>
                              </td>

                              <td>
                                <strong>{task.customer.name}</strong>
                                <span className="admin-task-customer-email">
                                  {task.customer.email}
                                </span>
                              </td>

                              <td>{task.category.name}</td>

                              <td>
                                {task.pickup_locality}
                                {task.dropoff_locality && (
                                  <span className="admin-task-dropoff">
                                    To: {task.dropoff_locality}
                                  </span>
                                )}
                              </td>

                              <td>
                                {new Date(task.window_start).toLocaleString()}
                              </td>

                              <td>
                                <span className={`status ${task.status}`}>
                                  {formatStatus(task.status)}
                                </span>
                              </td>

                              <td>
                                {task.provider_assignments.length === 0 ? (
                                  <span className="admin-task-dispatch-empty">
                                    {task.status === "pending" ? "Matching providers…" : "No provider yet"}
                                  </span>
                                ) : (
                                  <div className="admin-task-dispatch-list">
                                    {task.provider_assignments.map((assignment) => (
                                      <span key={assignment.booking_id}>
                                        <strong>{assignment.provider_name}</strong>
                                        <small>{formatStatus(assignment.status)}{assignment.distance_km == null ? "" : ` · ${assignment.distance_km.toFixed(1)} km`}</small>
                                      </span>
                                    ))}
                                  </div>
                                )}
                              </td>

                              <td>
                                {task.status === "pending_review" ? (
                                  <div className="admin-task-actions">
                                    <button
                                      className="primary-button"
                                      disabled={
                                        reviewingTaskId === task.task_id
                                      }
                                      onClick={() =>
                                        void handleTaskReview(
                                          task.task_id,
                                          "approved",
                                        )
                                      }
                                    >
                                      {reviewingTaskId === task.task_id
                                        ? "Please wait..."
                                        : "Approve"}
                                    </button>

                                    <button
                                      className="secondary-button"
                                      disabled={
                                        reviewingTaskId === task.task_id
                                      }
                                      onClick={() =>
                                        void handleTaskReview(
                                          task.task_id,
                                          "rejected",
                                        )
                                      }
                                    >
                                      Reject
                                    </button>
                                  </div>
                                ) : (
                                  "Ã¢â‚¬”"
                                )}
                              </td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>

                  <div className="admin-tasks-pagination">
                    <span>
                      Showing {adminTasksTotal === 0 ? 0 : adminTasksOffset + 1}
                      {"–"}
                      {Math.min(
                        adminTasksOffset + adminTasks.length,
                        adminTasksTotal,
                      )}{" "}
                      of {adminTasksTotal} tasks
                    </span>

                    <div>
                      <button
                        className="secondary-button"
                        disabled={adminTasksOffset === 0}
                        onClick={() =>
                          setAdminTasksOffset(
                            Math.max(0, adminTasksOffset - adminTasksLimit),
                          )
                        }
                      >
                        Previous
                      </button>

                      <button
                        className="secondary-button"
                        disabled={
                          adminTasksOffset + adminTasksLimit >= adminTasksTotal
                        }
                        onClick={() =>
                          setAdminTasksOffset(
                            adminTasksOffset + adminTasksLimit,
                          )
                        }
                      >
                        Next
                      </button>
                    </div>
                  </div>
                </>
              )}
            </section>
          )}
          {user.role !== "admin" && activeNav === "Overview" && (
            <>
              <section className="welcome-row">
                <div>
                  <div className="eyebrow">
                    LOCAL SERVICES, THOUGHTFULLY MATCHED
                  </div>

                  <h1>
                    {new Date().getHours() < 12
                      ? "Good morning"
                      : new Date().getHours() < 17
                        ? "Good afternoon"
                        : "Good evening"}
                    , {firstName} <span aria-hidden="true">âœ¦</span>
                  </h1>

                  <p>Home, errands and everyday work, all in one place.</p>
                </div>

                <button
                  className="primary-button"
                  onClick={() =>
                    document
                      .getElementById("services")
                      ?.scrollIntoView({ behavior: "smooth", block: "start" })
                  }
                >
                  <Plus
                    size={15}
                    style={{ verticalAlign: "middle", marginRight: 5 }}
                  />
                  Book a service
                </button>
              </section>

              {user.role === "customer" && (
                <FixoraShowcase
                  services={[
                    { id: "ac", name: "AC Service", image: "/images/faults/ac-fault.jpg", eta: "Typical arrival · 18 mins", price: "From ₹499" },
                    { id: "plumbing", name: "Plumbing", serviceTitle: "Plumber", image: "/images/faults/plumbing-fault.jpg", eta: "Typical arrival · 18 mins", price: "From ₹299" },
                    { id: "electrical", name: "Electrical", serviceTitle: "Electrician", image: "/images/faults/electrical-fault.jpg", eta: "Typical arrival · 22 mins", price: "From ₹299" },
                    { id: "termite", name: "Termite Control", serviceTitle: "Pest Control", image: "/images/faults/termite-damage.jpg", eta: "Inspection · Today", price: "From ₹799" },
                    { id: "cleaning", name: "Cleaning", serviceTitle: "Deep Cleaning", image: "/images/faults/cleaning-problem.jpg", eta: "Typical availability · Today", price: "From ₹799" },
                    { id: "appliance", name: "Appliance Repair", image: "/images/faults/appliance-fault.jpg", eta: "Typical arrival · 25 mins", price: "From ₹399" },
                  ]}
                  onChoosePhoto={(file) => {
                    if (bookingPhotoUrl) URL.revokeObjectURL(bookingPhotoUrl);
                    setBookingPhotoFile(file);
                    setBookingPhotoUrl(URL.createObjectURL(file));
                    setBookingPhotoName(file.name);
                    setPhotoDiagnosis(null);
                    setPhotoDiagnosisConfirmed(false);
                    setBookingMethod("photo");
                  }}
                  onAnalyzePhoto={() => { void diagnoseSelectedPhoto(); }}
                  onUseSamplePhoto={(serviceName) => { setBookingServiceTitle(serviceName); }}
                  onBookService={(serviceName) => {
                    setBookingServiceTitle(serviceName);
                    setSelectedServiceTitle(serviceName);
                    setBookingMethod("photo");
                    setPhotoDiagnosis(null);
                    setPhotoDiagnosisConfirmed(false);
                    setActiveNav("Book");
                    setActiveMobileTab("book");
                    setBookingStep(1);
                    window.setTimeout(() => document.getElementById("booking-flow")?.scrollIntoView({ behavior: "smooth", block: "start" }), 100);
                  }}
                  onSelectService={(service) => { setBookingServiceTitle(service.name); setSelectedServiceTitle(service.name); }}
                />
              )}

              <section className="marketplace-hero">
                <div className="marketplace-hero-main">
                  <div className="marketplace-kicker">
                    FIXORA · HAR KAAM, EK APP
                  </div>
                  <h2>Anything, Done For You.</h2>
                  <p>
                    Pick a service, or tell us what needs doing in a few words.
                    We’ll help arrange the right next step.
                  </p>

                  <div className="fixora-command-row" id="fixora-command">
  <button
    className="primary-button"
    type="button"
    onClick={() => {
      if (bookingPhotoUrl) URL.revokeObjectURL(bookingPhotoUrl);
      setBookingPhotoUrl("");
      setBookingPhotoFile(null);
      setBookingPhotoName("");
      setPhotoDiagnosis(null);
      setPhotoDiagnosisConfirmed(false);
      setRequest("");
      setBookingMethod(null);
      setActiveNav("Book");
      setActiveMobileTab("book");
      setBookingStep(1);
      window.setTimeout(() => {
        document.getElementById("booking-flow")?.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 80);
    }}
  >
    <Sparkles size={16} /> Start with a photo or description
    <ArrowUpRight size={15} />
  </button>
</div>
<p className="photo-service-context">
  Upload a photo, describe the issue, or use both. You stay in control of the AI diagnosis.
</p>

                  <div className="service-search-stack">
                    <label className="service-search">
                      <Search size={17} aria-hidden="true" />
                      <input
                        value={serviceSearch}
                        onChange={(event) => {
                          setServiceSearch(event.target.value);
                        }}
                        placeholder="Search services"
                        aria-label="Search services"
                        aria-autocomplete="list"
                        aria-controls="service-search-options"
                      />
                      <span>
                        {serviceSearch.trim()
                          ? `${matchingServiceOptions.length} options`
                          : `${serviceCount} services`}
                      </span>
                    </label>
                    {serviceSearch.trim() && (
                      <div
                        className="service-search-suggestions"
                        id="service-search-options"
                        role="listbox"
                        aria-label="Matching services"
                      >
                        {matchingServiceOptions.length ? (
                          matchingServiceOptions.map((service) => (
                            <button
                              key={`${service.categoryTitle}-${service.title}`}
                              type="button"
                              role="option"
                              aria-selected="false"
                              onClick={() => {
                                setServiceSearch("");
                                setPendingBookingMessage(
                                  "urgent" in service && service.urgent
                                    ? `${service.prompt} today, within 30 minutes`
                                    : service.prompt,
                                );
                              }}
                            >
                              <span>
                                <strong>{service.title}</strong>
                                <small>
                                  {service.categoryTitle} · {service.detail}
                                </small>
                              </span>
                              <ArrowUpRight size={15} />
                            </button>
                          ))
                        ) : (
                          <p>
                            No matching service. Try Ã¢â‚¬Å“plumberÃ¢â‚¬ or Ã¢â‚¬Å“deliveryÃ¢â‚¬.
                          </p>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="marketplace-trust-row">
                    <span>
                      <CheckCircle2 size={14} /> Local provider matching
                    </span>
                    <span>
                      <CheckCircle2 size={14} /> Booking updates in one place
                    </span>
                  </div>

                  <button
                    type="button"
                    className="describe-job-link"
                    onClick={() =>
                      document
                        .getElementById("fixora-command")
                        ?.scrollIntoView({
                          behavior: "smooth",
                          block: "center",
                        })
                    }
                  >
                    Have something unusual? Tell Fixora in a few words{" "}
                    <ArrowUpRight size={14} />
                  </button>

                  {assistantError && !submittedRequest && (
                    <p className="assistant-error" role="alert">
                      {assistantError}
                    </p>
                  )}

                  {submittedRequest && (
                    <div className="assistant-result">
                      <p className="assistant-user-message">
                        {submittedRequest}
                      </p>

                      {assistantLoading && (
                        <p className="assistant-status">
                          Finding the right service details...
                        </p>
                      )}

                      {assistantError && (
                        <p className="assistant-error">{assistantError}</p>
                      )}

                      {assistantResponse && (
                        <div className="assistant-reply">
                          <strong>Request details</strong>

                          <div className="assistant-details">
                            <p>
                              <strong>Service:</strong>{" "}
                              {assistantResponse.extracted_details
                                .category_name || "Not identified"}
                            </p>

                            <p>
                              <strong>Pickup:</strong>{" "}
                              {assistantResponse.extracted_details
                                .pickup_locality || "Not provided"}
                            </p>

                            <p>
                              <strong>Date:</strong>{" "}
                              {assistantResponse.extracted_details
                                .requested_date || "Not provided"}
                            </p>

                            <p>
                              <strong>Arrival:</strong>{" "}
                              {assistantResponse.extracted_details
                                .window_start_time || "Not specified"}
                            </p>

                            <p>
                              <strong>Finish:</strong>{" "}
                              {assistantResponse.extracted_details
                                .window_end_time ||
                                "Flexible, planned using the usual service duration"}
                            </p>

                            <p>
                              <strong>Duration:</strong>{" "}
                              {assistantResponse.extracted_details.duration_min
                                ? `${assistantResponse.extracted_details.duration_min} minutes`
                                : "Not specified"}
                            </p>
                          </div>

                          {assistantResponse.clarification_question && (
                            <p>{assistantResponse.clarification_question}</p>
                          )}

                          {assistantResponse.intent === "ask_services" && (
                            <p>
                              I can help you explore available assistance
                              services.
                            </p>
                          )}

                          {assistantResponse.intent === "ask_how_it_works" && (
                            <p>
                              Tell me what you need, and I'll help identify the
                              task details.
                            </p>
                          )}

                          {assistantResponse.intent ===
                            "general_conversation" && (
                            <p>
                              I'm here to help. Tell me what you would like
                              assistance with.
                            </p>
                          )}

                          {assistantResponse.intent === "unknown" && (
                            <p>
                              I couldn't understand that request. Could you
                              describe it another way?
                            </p>
                          )}

                          {assistantResponse.intent === "create_task" && (
                            <>
                              <p>
                                {assistantResponse.ready_for_task_creation
                                  ? "Your service is ready. Confirm the pickup point to continue."
                                  : "A little more detail is needed to schedule this service."}
                              </p>

                              {assistantResponse.ready_for_task_creation && (
                                <div style={{ marginTop: 16 }}>
                                  {requiresDropoff(assistantResponse.extracted_details.category_name) && (
                                    <label className="handoff-destination-field">
                                      <span>
                                        {assistantResponse.extracted_details.category_name?.toLowerCase() ===
                                        "document delivery"
                                          ? "Recipient’s delivery area"
                                          : "Drop-off area"}
                                      </span>
                                      <input
                                        value={deliveryDestination}
                                        onChange={(event) =>
                                          setDeliveryDestination(
                                            event.target.value,
                                          )
                                        }
                                        placeholder="Area or landmark (no document details)"
                                        maxLength={150}
                                      />
                                      <small>
                                        {assistantResponse.extracted_details.category_name?.toLowerCase() ===
                                        "document delivery"
                                          ? "Only the delivery area is shared. Never enter or upload private document contents."
                                          : "Add the receiving area or landmark."}
                                      </small>
                                    </label>
                                  )}

                                  <p>
                                    <strong>Select pickup location</strong>
                                  </p>

                                  <LocationPicker
                                    onLocationSelect={setPickupLocation}
                                  />

                                  {pickupLocation && (
                                    <button
                                      onClick={() => void handleCreateTask()}
                                      disabled={
                                        taskCreating ||
                                        ([
                                          "delivery",
                                          "document delivery",
                                        ].includes(
                                          assistantResponse.extracted_details.category_name?.toLowerCase() ??
                                            "",
                                        ) &&
                                          !deliveryDestination.trim())
                                      }
                                      className="primary-button"
                                      style={{ marginTop: 14 }}
                                    >
                                      {taskCreating
                                        ? "Creating task..."
                                        : "Confirm & Create Task"}
                                    </button>
                                  )}
                                </div>
                              )}
                            </>
                          )}

                          {createdTask && (
                            <div style={{ marginTop: 14 }}>
                              <strong>
                                {createdTask.status === "pending_review"
                                  ? "Private delivery sent for review"
                                  : "Service request created"}
                              </strong>
                              <p>
                                {createdTask.status === "pending_review"
                                  ? "Our team will review the sealed handoff before provider matching."
                                  : createdTask.status === "matched"
                                    ? "Your request has been created. Choose your provider in Step 4."
                                    : createdTask.status === "pending"
                                      ? "Your request is saved. Fixora is finding available verified providers."
                                      : `Status: ${createdTask.status}`}
                              </p>
                              {createdTask.status === "matched" && (
  <section className="inline-provider-match">
    <div className="inline-provider-heading">
      <span className="marketplace-eyebrow">FIXORA MATCH</span>
      <h4>Your verified providers are ready</h4>
      <p>Choose who should receive your request. They have 10 minutes to respond.</p>
    </div>
    <div className="inline-provider-grid">
      {customerBookings
        .filter((booking) =>
          booking.task_id === createdTask.id &&
          booking.status === "waiting_customer_choice"
        )
        .sort((a, b) => b.match_score - a.match_score)
        .map((booking) => (
          <article className="inline-provider-card" key={booking.booking_id}>
            <div className="inline-provider-avatar">
              {booking.provider_name.trim().slice(0, 1).toUpperCase()}
            </div>
            <div className="inline-provider-info">
              <span className="inline-provider-category">{booking.category_name}</span>
              <h5>{booking.provider_name}</h5>
              <p>
                <span>â˜…</span> {booking.provider_rating?.toFixed(1) ?? "New"} rating
                {" · "}
                {booking.distance_km == null ? "Nearby" : `${booking.distance_km.toFixed(1)} km away`}
              </p>
              <strong>
                ₹{booking.cost_tracking.estimated_min}–₹{booking.cost_tracking.estimated_max}
              </strong>
            </div>
            <button
              type="button"
              className="primary-button inline-provider-button"
              disabled={selectingProviderId !== null}
              onClick={() => void selectRecommendedProvider(booking)}
            >
              {selectingProviderId === booking.booking_id ? "Sending..." : "Choose provider"}
            </button>
          </article>
        ))}
    </div>
    {customerBookings.filter((booking) =>
      booking.task_id === createdTask.id &&
      booking.status === "waiting_customer_choice"
    ).length === 0 && (
      <p className="inline-provider-waiting">
        Finding available verified providers. Please refresh in a moment.
      </p>
    )}
    {providerSelectionNotice && <p className="assistant-status">{providerSelectionNotice}</p>}
    {providerSelectionError && <p className="assistant-error">{providerSelectionError}</p>}
  </section>
)}
                              {createdTask.startWorkCode && (
                                <div className="customer-otp-card">
                                  <span>4-digit work-start OTP</span>
                                  <strong>{createdTask.startWorkCode}</strong>
                                  <small>
                                    Share this code with your verified provider
                                    in person only when they arrive.
                                  </small>
                                </div>
                              )}
                              {createdTask.handoffCode && (
                                <div className="customer-handoff-code">
                                  <span>One-time recipient code</span>
                                  <strong>{createdTask.handoffCode}</strong>
                                  <button
                                    type="button"
                                    onClick={() => void copyHandoffCode()}
                                  >
                                    {handoffCodeCopied
                                      ? "Code copied"
                                      : "Copy code"}
                                  </button>
                                  <small>
                                    Give this code to the intended recipient.
                                    They share it with the provider only after
                                    receiving the sealed document.
                                  </small>
                                </div>
                              )}
                              <button
                                className="text-link"
                                onClick={() => setActiveNav("My Tasks")}
                              >
                                View your tasks <ArrowUpRight size={13} />
                              </button>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>

                <aside className="home-explorer-panel">
                  <div className="home-explorer-copy">
                    <span className="marketplace-kicker">FIXORA SERVICES</span>
                    <h3>One place for everyday help</h3>
                    <p>
                      Pick a service area to see the real options available in
                      Fixora.
                    </p>
                  </div>
                  <div className="home-service-shortcut-grid">
                    {serviceCategories.map((category) => {
                      const Icon = category.icon;
                      return (
                        <button
                          key={category.id}
                          type="button"
                          onClick={() => {
                            setExpandedCategoryId(category.id);
                            document
                              .getElementById("services")
                              ?.scrollIntoView({
                                behavior: "smooth",
                                block: "start",
                              });
                          }}
                        >
                          <span>
                            <Icon size={16} />
                          </span>
                          <strong>{category.title}</strong>
                          <small>{category.services.length} services</small>
                          <ArrowUpRight size={14} />
                        </button>
                      );
                    })}
                  </div>
                </aside>
              </section>

              <section className="quick-booking-section" id="services">
                <div className="section-heading">
                  <div>
                    <h2>What can we take off your list?</h2>
                    <p>Choose once to start. Add a pickup point and confirm.</p>
                  </div>
                  <span className="quick-booking-note">
                    Flexible finish? We plan with a typical duration; providers
                    mark the job done when it’s done.
                  </span>
                </div>

                <div className="service-slot-controls">
                  <label>
                    <span>Preferred day</span>
                    <input
                      type="date"
                      min={getLocalDateInputValue()}
                      value={serviceDate}
                      onChange={(event) => setServiceDate(event.target.value)}
                    />
                  </label>
                  <label>
                    <span>Arrive around</span>
                    <select
                      value={serviceTime}
                      onChange={(event) => setServiceTime(event.target.value)}
                    >
                      <option value="09:00">9:00 AM</option>
                      <option value="11:00">11:00 AM</option>
                      <option value="14:00">2:00 PM</option>
                      <option value="16:00">4:00 PM</option>
                    </select>
                  </label>
                  <span className="service-slot-hint">
                    Choose when help should arrive. Finish time can stay
                    flexible.
                  </span>
                </div>

                <div className="service-category-grid">
                  {filteredServiceCategories.map((category) => {
                    const Icon = category.icon;
                    const expanded =
                      Boolean(serviceSearch.trim()) ||
                      expandedCategoryId === category.id;
                    return (
                      <article
                        className={
                          "service-category-card tone-" +
                          category.tone +
                          (category.id === "emergency" ? " is-emergency" : "")
                        }
                        key={category.id}
                      >
                        <button
                          type="button"
                          className="service-category-toggle"
                          aria-expanded={expanded}
                          onClick={() =>
                            setExpandedCategoryId(expanded ? "" : category.id)
                          }
                        >
                          <span className="service-category-icon">
                            <Icon size={19} />
                          </span>
                          <span className="service-category-copy">
                            <strong>{category.title}</strong>
                            <small>{category.detail}</small>
                          </span>
                          <span className="service-category-count">
                            {category.services.length}
                          </span>
                          <ChevronDown
                            className={expanded ? "is-rotated" : ""}
                            size={17}
                          />
                        </button>
                        {expanded && (
                          <div className="service-category-options">
                            {category.services.map((service) => (
                              <button
                                key={service.title}
                                type="button"
                                className={
                                  "service-option" +
                                  (selectedServiceTitle === service.title
                                    ? " is-selected"
                                    : "")
                                }
                                disabled={assistantLoading || !serviceDate}
                                onClick={() => handleQuickBooking(service)}
                              >
                                <span>
                                  <strong>{service.title}</strong>
                                  <small>{service.detail}</small>
                                </span>
                                <ArrowUpRight size={15} />
                              </button>
                            ))}
                          </div>
                        )}
                      </article>
                    );
                  })}
                </div>
                {filteredServiceCategories.length === 0 && (
                  <p className="service-search-empty">
                    No matching service. Try another word or describe the job.
                  </p>
                )}

                <div className="quick-booking-grid legacy-quick-booking-grid">
                  {filteredQuickBookings.map(
                    ({ title, detail, prompt, icon: Icon }) => (
                      <button
                        className="quick-booking-card"
                        key={title}
                        type="button"
                        disabled={assistantLoading || !serviceDate}
                        onClick={() =>
                          void handleRequest(
                            `${prompt} on ${serviceDateLabel} at ${serviceTimeLabel}`,
                            true,
                          )
                        }
                      >
                        <span className="quick-booking-icon">
                          <Icon size={19} />
                        </span>
                        <span className="quick-booking-copy">
                          <strong>{title}</strong>
                          <small>{detail}</small>
                        </span>
                        <span
                          className="quick-booking-arrow"
                          aria-hidden="true"
                        >
                          Ã¢â€ —
                        </span>
                      </button>
                    ),
                  )}
                </div>
                {filteredQuickBookings.length === 0 && (
                  <p className="service-search-empty">
                    No matching service. Try another word or describe the job.
                  </p>
                )}

                <div className="private-delivery-promise">
                  <div className="private-delivery-icon">
                    <CheckCircle2 size={19} />
                  </div>
                  <div>
                    <strong>
                      Private document delivery, handled with care
                    </strong>
                    <p>
                      Sealed handoff, team review and recipient code
                      verification. No document upload or contents stored in the
                      task.
                    </p>
                  </div>
                  <span className="private-delivery-badge">
                    PRIVATE HANDOFF
                  </span>
                </div>
              </section>

              <div className="lower-grid">
                <section className="panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Recent tasks</h3>
                      <p>Keep track of your assistance requests.</p>
                    </div>

                    <button
                      className="text-link"
                      onClick={() => setActiveNav("My Tasks")}
                    >
                      View all
                    </button>
                  </div>

                  {tasksLoading && customerTasks.length === 0 && (
                    <p className="assistant-status">Loading your tasks...</p>
                  )}

                  {tasksError && (
                    <p className="assistant-error">{tasksError}</p>
                  )}

                  {!tasksLoading &&
                    !tasksError &&
                    customerTasks.length === 0 && (
                      <p className="assistant-status">
                        No tasks yet. Create your first task with Fixora.
                      </p>
                    )}

                  {customerTasks.slice(0, 3).map(renderTaskRow)}
                </section>

                <section className="panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Your activity</h3>
                      <p>A live snapshot of your assistance requests.</p>
                    </div>

                    <Activity size={17} color="#557c68" />
                  </div>

                  {tasksLoading && customerTasks.length === 0 ? (
                    <p className="assistant-status">
                      Loading your latest activity...
                    </p>
                  ) : tasksError ? (
                    <p className="assistant-error">
                      Activity is temporarily unavailable. {tasksError}
                    </p>
                  ) : (
                    <div className="activity-summary">
                      <div className="recommendation">
                        <div className="recommendation-top">
                          <strong>In progress</strong>
                          <span className="match-score">{activeTaskCount}</span>
                        </div>
                        <p>
                          {activeTaskCount === 1
                            ? "One request needs attention."
                            : `${activeTaskCount} requests need attention.`}
                        </p>
                      </div>
                      <div className="recommendation">
                        <div className="recommendation-top">
                          <strong>Completed</strong>
                          <span className="match-score">
                            {completedTaskCount}
                          </span>
                        </div>
                        <p>
                          {completedTaskCount === 1
                            ? "Request completed through Fixora."
                            : "Requests completed through Fixora."}
                        </p>
                      </div>
                      <button
                        className="text-link"
                        onClick={() => setActiveNav("My Tasks")}
                      >
                        Track all {customerTasks.length} requests{" "}
                        <ArrowUpRight size={13} />
                      </button>
                    </div>
                  )}
                </section>
              </div>
            </>
          )}
          {activeNav === "Describe a job" && (
            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h3>Describe a job</h3>
                  <p>
                    A short description is enough. We’ll work out the service,
                    schedule and next step.
                  </p>
                </div>
                <Wrench size={20} color="#557c68" />
              </div>

              <div className="ai-input">
                <input
                  value={request}
                  onChange={(event) => setRequest(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter") void handleRequest();
                  }}
                  placeholder="Describe the assistance you need..."
                  aria-label="Describe your task"
                />

                <button
                  className={`voice-button ${voiceListening ? "is-listening" : ""}`}
                  type="button"
                  onClick={handleVoiceInput}
                  aria-label={
                    voiceListening
                      ? "Listening for your request"
                      : "Speak your request"
                  }
                  title={voiceListening ? "Listening…" : "Speak your request"}
                >
                  <Mic size={15} />
                </button>

                <button
                  onClick={() => void handleRequest()}
                  disabled={assistantLoading}
                >
                  {assistantLoading ? "Finding details..." : "Find help"}
                </button>
              </div>

              {assistantError && !submittedRequest && (
                <p className="assistant-error" role="alert">
                  {assistantError}
                </p>
              )}

              {submittedRequest && (
                <div className="assistant-result">
                  <p className="assistant-user-message">{submittedRequest}</p>

                  {assistantLoading && (
                    <p className="assistant-status">
                      Finding the service details...
                    </p>
                  )}

                  {assistantError && (
                    <p className="assistant-error">{assistantError}</p>
                  )}

                  {assistantResponse && (
                    <div className="assistant-reply">
                      <strong>Request details</strong>

                      <div className="assistant-details">
                        <p>
                          <strong>Service:</strong>{" "}
                          {assistantResponse.extracted_details.category_name ||
                            "Not identified"}
                        </p>
                        <p>
                          <strong>Pickup:</strong>{" "}
                          {assistantResponse.extracted_details
                            .pickup_locality || "Not provided"}
                        </p>
                        <p>
                          <strong>Date:</strong>{" "}
                          {assistantResponse.extracted_details.requested_date ||
                            "Not provided"}
                        </p>
                        <p>
                          <strong>Duration:</strong>{" "}
                          {assistantResponse.extracted_details.duration_min
                            ? `${assistantResponse.extracted_details.duration_min} minutes`
                            : "Not specified"}
                        </p>
                      </div>

                      {assistantResponse.clarification_question && (
                        <p>{assistantResponse.clarification_question}</p>
                      )}

                      {assistantResponse.intent === "create_task" && (
                        <>
                          <p>
                            {assistantResponse.ready_for_task_creation
                              ? "Select your pickup location to continue."
                              : "Let me collect a few more details to understand your task."}
                          </p>

                          {assistantResponse.ready_for_task_creation && (
                            <div style={{ marginTop: 16 }}>
                              {requiresDropoff(assistantResponse.extracted_details.category_name) && (
                                <label className="handoff-destination-field">
                                  <span>
                                    {assistantResponse.extracted_details.category_name?.toLowerCase() ===
                                    "document delivery"
                                      ? "Recipient’s delivery area"
                                      : "Drop-off area"}
                                  </span>
                                  <input
                                    value={deliveryDestination}
                                    onChange={(event) =>
                                      setDeliveryDestination(event.target.value)
                                    }
                                    placeholder="Area or landmark (no document details)"
                                    maxLength={150}
                                  />
                                  <small>
                                    {assistantResponse.extracted_details.category_name?.toLowerCase() ===
                                    "document delivery"
                                      ? "Only the delivery area is shared. Never enter or upload private document contents."
                                      : "Add the receiving area or landmark."}
                                  </small>
                                </label>
                              )}

                              <LocationPicker
                                onLocationSelect={setPickupLocation}
                              />

                              {pickupLocation && (
                                <button
                                  onClick={() => void handleCreateTask()}
                                  disabled={
                                    taskCreating ||
                                    (requiresDropoff(assistantResponse.extracted_details.category_name) &&
                                      !deliveryDestination.trim())
                                  }
                                  className="primary-button"
                                  style={{ marginTop: 14 }}
                                >
                                  {taskCreating
                                    ? "Creating task..."
                                    : "Confirm & Create Task"}
                                </button>
                              )}
                            </div>
                          )}
                        </>
                      )}

                      {createdTask && (
                        <div style={{ marginTop: 14 }}>
                          <strong>
                            {createdTask.status === "pending_review"
                              ? "Private delivery sent for review"
                              : "Service request created"}
                          </strong>
                          <p>
                            {createdTask.status === "pending_review"
                              ? "Our team will review the sealed handoff before provider matching."
                              : createdTask.status === "matched"
                                ? "Your request has been created. Choose your provider in Step 4."
                                : createdTask.status === "pending"
                                  ? "Your request is saved. Fixora is finding available verified providers."
                                  : `Status: ${createdTask.status}`}
                          </p>
                          {createdTask.status === "matched" && (
  <section className="inline-provider-match">
    <div className="inline-provider-heading">
      <span className="marketplace-eyebrow">FIXORA MATCH</span>
      <h4>Your verified providers are ready</h4>
      <p>Choose who should receive your request. They have 10 minutes to respond.</p>
    </div>
    <div className="inline-provider-grid">
      {customerBookings
        .filter((booking) =>
          booking.task_id === createdTask.id &&
          booking.status === "waiting_customer_choice"
        )
        .sort((a, b) => b.match_score - a.match_score)
        .map((booking) => (
          <article className="inline-provider-card" key={booking.booking_id}>
            <div className="inline-provider-avatar">
              {booking.provider_name.trim().slice(0, 1).toUpperCase()}
            </div>
            <div className="inline-provider-info">
              <span className="inline-provider-category">{booking.category_name}</span>
              <h5>{booking.provider_name}</h5>
              <p>
                <span>â˜…</span> {booking.provider_rating?.toFixed(1) ?? "New"} rating
                {" · "}
                {booking.distance_km == null ? "Nearby" : `${booking.distance_km.toFixed(1)} km away`}
              </p>
              <strong>
                ₹{booking.cost_tracking.estimated_min}–₹{booking.cost_tracking.estimated_max}
              </strong>
            </div>
            <button
              type="button"
              className="primary-button inline-provider-button"
              disabled={selectingProviderId !== null}
              onClick={() => void selectRecommendedProvider(booking)}
            >
              {selectingProviderId === booking.booking_id ? "Sending..." : "Choose provider"}
            </button>
          </article>
        ))}
    </div>
    {customerBookings.filter((booking) =>
      booking.task_id === createdTask.id &&
      booking.status === "waiting_customer_choice"
    ).length === 0 && (
      <p className="inline-provider-waiting">
        Finding available verified providers. Please refresh in a moment.
      </p>
    )}
    {providerSelectionNotice && <p className="assistant-status">{providerSelectionNotice}</p>}
    {providerSelectionError && <p className="assistant-error">{providerSelectionError}</p>}
  </section>
)}
                          {createdTask.startWorkCode && (
                            <div className="customer-otp-card">
                              <span>4-digit work-start OTP</span>
                              <strong>{createdTask.startWorkCode}</strong>
                              <small>
                                Share this code with your verified provider in
                                person only when they arrive.
                              </small>
                            </div>
                          )}
                          {createdTask.handoffCode && (
                            <div className="customer-handoff-code">
                              <span>One-time recipient code</span>
                              <strong>{createdTask.handoffCode}</strong>
                              <button
                                type="button"
                                onClick={() => void copyHandoffCode()}
                              >
                                {handoffCodeCopied
                                  ? "Code copied"
                                  : "Copy code"}
                              </button>
                              <small>
                                Give this code to the intended recipient. They
                                share it with the provider only after receiving
                                the sealed document.
                              </small>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </section>
          )}
          {activeNav === "My Tasks" && (
            <section className="panel customer-tasks-panel">
              <div className="panel-heading">
                <div>
                  <h3>My Tasks</h3>
                  <p>All your assistance requests in one place.</p>
                </div>

                <button
                  className="text-link"
                  onClick={() => void refreshTasks()}
                  disabled={tasksLoading}
                >
                  <RefreshCw
                    size={14}
                    style={{ verticalAlign: "middle", marginRight: 5 }}
                  />
                  Refresh
                </button>
              </div>

              {customerBookings.some((booking) => booking.status === "proposed") && (
                <section className="provider-choice-pending customer-provider-pending" role="status">
                  {customerBookings
                    .filter((booking) => booking.status === "proposed")
                    .map((booking) => (
                      <p key={booking.booking_id}>
                        <strong>{booking.provider_name}</strong> has received your request and is responding. Fixora checks for a reply for 10 minutes.
                      </p>
                    ))}
                  {providerSelectionError && <p className="assistant-error">{providerSelectionError}</p>}
                </section>
              )}

              {customerBookings.some((booking) =>
                ["accepted", "on_the_way", "in_progress"].includes(
                  booking.status,
                ),
              ) && (
                <section className="customer-live-bookings">
                  <div className="live-bookings-heading">
                    <div>
                      <span className="marketplace-eyebrow">LIVE SERVICE</span>
                      <h3>Track your provider</h3>
                      <p>
                        Location updates appear when your provider shares GPS
                        while travelling.
                      </p>
                    </div>
                    <button
                      className="secondary-button"
                      type="button"
                      onClick={() => void refreshTasks()}
                      disabled={tasksLoading}
                    >
                      <RefreshCw size={14} /> Refresh
                    </button>
                  </div>
                  <Suspense
                    fallback={
                      <p className="assistant-status">Loading your live map…</p>
                    }
                  >
                    <div className="live-tracking-grid">
                      {customerBookings
                        .filter((booking) =>
                          ["accepted", "on_the_way", "arrived", "in_progress"].includes(
                            booking.status,
                          ),
                        )
                        .map((booking) => (
                          <div className="customer-live-booking-item" key={booking.booking_id}>
                            <BookingCommandDock
                              status={formatStatus(booking.status)}
                              serviceName={booking.category_name}
                              etaMinutes={Math.max(1, Math.round((new Date(booking.scheduled_start).getTime() - Date.now()) / 60000))}
                              lockedPrice={`₹${booking.cost_tracking.estimated_min}–₹${booking.cost_tracking.estimated_max}`}
                              technicianName={booking.provider_name}
                              technicianId={`Provider ID · ${booking.provider_id.slice(0, 8).toUpperCase()}`}
                              rating={booking.provider_rating ?? undefined}
                              audioCall={<AudioCall bookingId={booking.booking_id} remoteUserId={booking.provider_id} remoteName={booking.provider_name} />}
                              liveMap={<LiveTrackingCard booking={booking} />}
                              priceLock={<BookingPriceLock taskId={booking.task_id} />}
                              onSOS={() => { if (window.confirm("For immediate danger, call India's emergency number 112. Continue?")) window.location.href = "tel:112"; }}
                            />
                          </div>
                        ))}
                    </div>
                  </Suspense>
                </section>
              )}

              

              <div style={{ marginBottom: 20 }}>
                <strong>{customerTasks.length} total tasks</strong>
              </div>

              {tasksLoading && (
                <p className="assistant-status">Loading your tasks...</p>
              )}

              {tasksError && (
                <div>
                  <p className="assistant-error">{tasksError}</p>
                  <button
                    className="text-link"
                    onClick={() => void refreshTasks()}
                  >
                    Try again
                  </button>
                </div>
              )}

              {!tasksLoading && !tasksError && customerTasks.length === 0 && (
                <div style={{ padding: "35px 10px", textAlign: "center" }}>
                  <ClipboardList
                    size={35}
                    color="#557c68"
                    style={{ marginBottom: 12 }}
                  />
                  <h3>No tasks yet</h3>
                  <p>Create your first assistance request with Fixora.</p>
                  <button
                    className="primary-button"
                    style={{ marginTop: 15 }}
                    onClick={() => setActiveNav("Overview")}
                  >
                    <Plus size={15} /> Create a task
                  </button>
                </div>
              )}

              {customerTasks.map(renderTaskRow)}
              {selectedTask &&
                createPortal(
                  <div
                    className="task-modal-backdrop"
                    onClick={() => setSelectedTask(null)}
                  >
                    <section
                      className="task-details-modal"
                      role="dialog"
                      aria-modal="true"
                      aria-labelledby="task-details-title"
                      onClick={(event) => event.stopPropagation()}
                    >
                      <header className="task-details-modal__header">
                        <div>
                          <span className="task-details-modal__eyebrow">
                            FIXORA · REQUEST
                          </span>
                          <h2 id="task-details-title">Task details</h2>
                          <p>
                            Review the request, schedule and service location.
                          </p>
                        </div>
                        <button
                          type="button"
                          className="task-modal-close"
                          aria-label="Close task details"
                          onClick={() => setSelectedTask(null)}
                        >
                          <span aria-hidden="true">Ãƒ—</span>
                        </button>
                      </header>

                      <dl className="task-detail-grid">
                        <div className="task-detail-field task-detail-field--wide">
                          <dt>Original request</dt>
                          <dd>{selectedTask.raw_text || "Not available"}</dd>
                        </div>
                        <div className="task-detail-field">
                          <dt>Status</dt>
                          <dd>
                            <span className="task-detail-status">
                              {formatStatus(selectedTask.status)}
                            </span>
                          </dd>
                        </div>
                        <div className="task-detail-field">
                          <dt>Task ID</dt>
                          <dd className="task-detail-id">{selectedTask.id}</dd>
                        </div>
                        <div className="task-detail-field task-detail-field--wide">
                          <dt>Pickup location</dt>
                          <dd>
                            {selectedTask.pickup_locality || "Not available"}
                          </dd>
                        </div>
                        <div className="task-detail-field task-detail-field--wide">
                          <dt>Drop-off location</dt>
                          <dd>
                            {selectedTask.dropoff_locality || "Not specified"}
                          </dd>
                        </div>
                        <div className="task-detail-field">
                          <dt>Starts</dt>
                          <dd>{formatDate(selectedTask.window_start)}</dd>
                        </div>
                        <div className="task-detail-field">
                          <dt>Expected duration</dt>
                          <dd>{selectedTask.duration_min} minutes</dd>
                        </div>
                        <div className="task-detail-field">
                          <dt>Ends</dt>
                          <dd>{formatDate(selectedTask.window_end)}</dd>
                        </div>
                        <div className="task-detail-field">
                          <dt>Language</dt>
                          <dd>{selectedTask.language || "Not specified"}</dd>
                        </div>
                        {(() => {
                          const activeBooking = customerBookings.find(
                            (booking) =>
                              booking.task_id === selectedTask.id &&
                              ["accepted", "on_the_way", "arrived", "in_progress"].includes(booking.status)
                          );
                          if (!activeBooking) return null;

                          const workOtp =
                            activeBooking.start_code ??
                            activeBooking.startCode ??
                            activeBooking.otp;

                          return (
                            <div className="task-detail-field task-detail-field--wide task-otp-field">
                              <dt>4-digit work-start OTP</dt>
                              <dd>
                                {workOtp ? (
                                  <>
                                    <strong className="task-otp-code">{workOtp}</strong>
                                    <small>Share this code with your provider in person when they are ready to start the work.</small>
                                  </>
                                ) : (
                                  <span className="task-otp-pending">OTP is not available yet. Refresh the task details or contact support.</span>
                                )}
                              </dd>
                            </div>
                          );
                        })()}
                        <div className="task-detail-field task-detail-field--wide">
                          <dt>Special requirements</dt>
                          <dd className="task-detail-requirements">
                            {Object.keys(
                              selectedTask.special_requirements ?? {},
                            ).length > 0
                              ? JSON.stringify(
                                  selectedTask.special_requirements,
                                  null,
                                  2,
                                )
                              : "No additional requirements."}
                          </dd>
                        </div>
                        <div className="task-detail-field task-detail-field--wide">
                          <dt>Created</dt>
                          <dd>{formatDate(selectedTask.created_at)}</dd>
                        </div>
                      </dl>
                    </section>
                  </div>,
                  document.body,
                )}
            </section>
          )}
                    {user.role === "customer" && activeNav === "My Receipts" && (
            <section className="panel customer-receipts-page">
              <div className="panel-heading">
                <div>
                  <span className="marketplace-eyebrow">CUSTOMER BILLING</span>
                  <h3>My Receipts</h3>
                  <p>View completed bookings, demo payment receipts and service reviews.</p>
                </div>
                <button className="text-link" type="button" onClick={() => void refreshTasks()} disabled={tasksLoading}>
                  <RefreshCw size={14} /> Refresh
                </button>
              </div>

              {customerBookings.filter((booking) => booking.status === "completed").length === 0 ? (
                <p className="assistant-status">No completed bookings yet. Your receipts will appear here after a service is completed.</p>
              ) : (
                <div className="settlement-grid">
                  {Array.from(
                    new Map(
                      customerBookings
                        .filter((booking) => booking.status === "completed")
                        .map((booking) => [booking.booking_id, booking] as const)
                    ).values()
                  ).map((booking) => (
                      <LocalBookingSettlement
                        key={booking.booking_id}
                        bookingId={booking.booking_id}
                        cost={booking.cost_tracking}
                      />
                    ))}
                </div>
              )}
            </section>
          )}
          {user.role !== "admin" && activeNav === "Providers" && (
            <section className="panel matching-panel">
              <div className="panel-heading">
                <div>
                  <h3>Find Assistance</h3>
                  <p>Tell Fixora what service you need to get started.</p>
                </div>
                <Users size={20} color="#557c68" />
              </div>

              <p>
                Fixora uses your task requirements to identify suitable
                assistance. Create a task to begin the matching process.
              </p>

              <button
                className="primary-button"
                style={{ marginTop: 18 }}
                onClick={() => setActiveNav("Overview")}
              >
                <Users size={15} /> Find suitable assistance
              </button>
            </section>
          )}
          {activeNav === "Matching & Planning" && user.role === "admin" && (
            <section className="panel admin-matching-panel">
              <div className="panel-heading">
                <div>
                  <h3>Intelligent Matching & Scheduling</h3>
                  <p>
                    F3 optimization engine · Live provider and task allocation
                  </p>
                </div>
                <GitBranch size={22} color="#557c68" />
              </div>

              <div className="matching-controls">
                <div>
                  <label
                    htmlFor="planning-date"
                    className="matching-date-label"
                  >
                    Planning date
                  </label>

                  <input
                    id="planning-date"
                    type="date"
                    value={planningDate}
                    onChange={(event) => setPlanningDate(event.target.value)}
                    className="matching-date-input"
                  />
                </div>

                <button
                  className="primary-button"
                  onClick={() => void handleMatchingRun()}
                  disabled={matchingLoading || !planningDate}
                >
                  <Activity
                    size={16}
                    style={{ marginRight: 7, verticalAlign: "middle" }}
                  />
                  {matchingLoading ? "Optimizing..." : "Run F3 Optimizer"}
                </button>
              </div>

              {matchingLoading && (
                <p className="assistant-status">
                  F3 is analyzing tasks, provider compatibility and schedules...
                </p>
              )}

              {matchingError && (
                <p className="assistant-error">{matchingError}</p>
              )}

              {matchingRun && (
                <>
                  <div className="matching-success">
                    <CheckCircle2 size={19} />
                    <strong>Optimization completed successfully</strong>
                  </div>

                  <div className="matching-metric-grid">
                    {[
                      {
                        label: "Total tasks",
                        value: matchingRun.metrics.total_tasks,
                      },
                      {
                        label: "Assigned tasks",
                        value: matchingRun.metrics.assigned_tasks,
                      },
                      {
                        label: "Unassigned",
                        value: matchingRun.metrics.unassigned_tasks,
                      },
                      {
                        label: "Assignment rate",
                        value: `${(matchingRun.metrics.assignment_rate * 100).toFixed(1)}%`,
                      },
                      {
                        label: "Travel time",
                        value: `${matchingRun.metrics.total_travel_minutes} min`,
                      },
                      {
                        label: "Runtime",
                        value: `${matchingRun.runtime_ms} ms`,
                      },
                    ].map((metric) => (
                      <div className="matching-metric-card" key={metric.label}>
                        <p className="matching-metric-label">{metric.label}</p>
                        <h2 className="matching-metric-value">
                          {metric.value}
                        </h2>
                      </div>
                    ))}
                  </div>

                  <div className="matching-run-meta">
                    <p>
                      Algorithm: <strong>{matchingRun.algorithm_name}</strong>
                      {" · "}
                      Bookings created:{" "}
                      <strong>{matchingRun.booking_count}</strong>
                    </p>

                    <p className="matching-run-id">
                      Run ID: {matchingRun.run_id}
                    </p>
                  </div>

                  {matchingDetails && (
                    <div className="matching-assignment-section">
                      <div className="panel-heading">
                        <div>
                          <h3>Optimization assignments</h3>
                          <p>
                            Live scheduling results for{" "}
                            {matchingDetails.input_summary.total_tasks} tasks{" "}
                            and {matchingDetails.input_summary.total_providers}{" "}
                            providers.
                          </p>
                        </div>
                      </div>

                      {matchingDetails.result.assignments.length === 0 && (
                        <p className="assistant-status">
                          No assignments were generated.
                        </p>
                      )}

                      {matchingDetails.result.assignments.map((assignment) => (
                        <div className="task-row" key={assignment.task_id}>
                          <div className="task-symbol">
                            <CheckCircle2 size={18} />
                          </div>

                          <div className="task-details">
                            <strong>
                              Task: {assignment.task_id.slice(0, 8)}
                            </strong>
                            <span>
                              Provider: {assignment.provider_id.slice(0, 8)}
                            </span>
                            <span>
                              Scheduled:{" "}
                              {formatScheduledTime(
                                assignment.scheduled_start_minute,
                              )}
                            </span>
                            <span>
                              Travel: {assignment.inbound_travel_minutes} min
                              {" · "}
                              Service: {assignment.service_minutes} min
                            </span>
                          </div>

                          <span className="status confirmed">Assigned</span>
                        </div>
                      ))}

                      {matchingDetails.result.unassigned_task_ids.length >
                        0 && (
                        <div className="matching-unassigned">
                          <strong>Unassigned tasks</strong>
                          {matchingDetails.result.unassigned_task_ids.map(
                            (taskId) => (
                              <p
                                key={taskId}
                                className="matching-unassigned-id"
                              >
                                {taskId}
                              </p>
                            ),
                          )}
                        </div>
                      )}

                      <p className="matching-data-source">
                        Data source: {matchingDetails.data_source}
                        {" · "}
                        Algorithm version: {matchingDetails.algorithm_version}
                      </p>
                    </div>
                  )}
                </>
              )}
              <div className="matching-history-section">
                <div className="panel-heading">
                  <div>
                    <h3>Matching Run History</h3>
                    <p>
                      Review previous optimization runs and their performance.
                    </p>
                  </div>
                  <Activity size={20} color="#557c68" />
                </div>

                {adminMatchingRunsLoading && (
                  <p className="assistant-status">
                    Loading matching history...
                  </p>
                )}

                {adminMatchingRunsError && (
                  <p className="assistant-error">{adminMatchingRunsError}</p>
                )}

                {!adminMatchingRunsLoading && !adminMatchingRunsError && (
                  <>
                    <div className="matching-history-table-wrapper">
                      <table className="matching-history-table">
                        <thead>
                          <tr>
                            <th>Run ID</th>
                            <th>Algorithm</th>
                            <th>Planning Date</th>
                            <th>Tasks</th>
                            <th>Assigned</th>
                            <th>Unassigned</th>
                            <th>Assignment Rate</th>
                            <th>Travel</th>
                            <th>Runtime</th>
                            <th>Data Source</th>
                          </tr>
                        </thead>

                        <tbody>
                          {adminMatchingRuns.length === 0 ? (
                            <tr>
                              <td colSpan={10}>No matching runs found.</td>
                            </tr>
                          ) : (
                            adminMatchingRuns.map((run) => (
                              <tr key={run.run_id}>
                                <td>
                                  <strong>{run.run_id.slice(0, 8)}</strong>
                                </td>
                                <td>
                                  <strong>{run.algorithm_name}</strong>
                                  <span className="matching-history-version">
                                    Version: {run.algorithm_version}
                                  </span>
                                </td>
                                <td>
                                  {run.planning_date
                                    ? new Date(
                                        `${run.planning_date}T00:00:00`,
                                      ).toLocaleDateString()
                                    : "Ã¢â‚¬”"}
                                </td>
                                <td>{run.total_tasks ?? "Ã¢â‚¬”"}</td>
                                <td>{run.assigned_tasks ?? "Ã¢â‚¬”"}</td>
                                <td>{run.unassigned_tasks ?? "Ã¢â‚¬”"}</td>
                                <td>
                                  {run.assignment_rate != null
                                    ? `${(run.assignment_rate * 100).toFixed(1)}%`
                                    : "Ã¢â‚¬”"}
                                </td>
                                <td>
                                  {run.metrics.total_travel_minutes != null
                                    ? `${run.metrics.total_travel_minutes} min`
                                    : "Ã¢â‚¬”"}
                                </td>
                                <td>{run.runtime_ms} ms</td>
                                <td>{run.data_source}</td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                    </div>

                    <div className="matching-history-pagination">
                      <span>
                        Showing{" "}
                        {adminMatchingRunsTotal === 0
                          ? 0
                          : adminMatchingRunsOffset + 1}
                        {"–"}
                        {Math.min(
                          adminMatchingRunsOffset + adminMatchingRuns.length,
                          adminMatchingRunsTotal,
                        )}{" "}
                        of {adminMatchingRunsTotal} runs
                      </span>

                      <div>
                        <button
                          className="secondary-button"
                          disabled={adminMatchingRunsOffset === 0}
                          onClick={() =>
                            setAdminMatchingRunsOffset(
                              Math.max(
                                0,
                                adminMatchingRunsOffset -
                                  adminMatchingRunsLimit,
                              ),
                            )
                          }
                        >
                          Previous
                        </button>

                        <button
                          className="secondary-button"
                          disabled={
                            adminMatchingRunsOffset + adminMatchingRunsLimit >=
                            adminMatchingRunsTotal
                          }
                          onClick={() =>
                            setAdminMatchingRunsOffset(
                              adminMatchingRunsOffset + adminMatchingRunsLimit,
                            )
                          }
                        >
                          Next
                        </button>
                      </div>
                    </div>
                  </>
                )}
              </div>
            </section>
          )}
          {activeNav === "Settings" && (
            <section className="panel account-settings-panel">
              <div className="panel-heading">
                <div>
                  <h3>Account Settings</h3>
                  <p>Manage your personal information and preferences.</p>
                </div>
                <Settings size={20} color="#557c68" />
              </div>

              <div className="settings-profile-summary">
                <div className="avatar settings-profile-avatar">{initials}</div>

                <div className="settings-profile-info">
                  <strong>{user.name}</strong>
                  <p>{user.email}</p>
                  <span>{roleLabel} account</span>
                </div>
              </div>

              <div className="settings-form">
                <h3 className="settings-form-title">Personal information</h3>
                <p className="settings-form-description">
                  Update how your information appears in Fixora.
                </p>

                <div className="settings-field">
                  <label htmlFor="profile-name">Full name</label>

                  <input
                    id="profile-name"
                    type="text"
                    value={profileName}
                    onChange={(event) => {
                      setProfileName(event.target.value);
                      setProfileMessage("");
                      setProfileError("");
                    }}
                    maxLength={100}
                    placeholder="Enter your full name"
                  />
                </div>

                <div className="settings-field settings-email-field">
                  <label htmlFor="profile-email">Email address</label>

                  <input
                    id="profile-email"
                    type="email"
                    value={user.email}
                    disabled
                  />

                  <p>Email address cannot be changed here.</p>
                </div>

                

                {profileError && (
                  <p className="assistant-error" style={{ marginBottom: 15 }}>
                    {profileError}
                  </p>
                )}

                {profileMessage && (
                  <p className="settings-success-message">{profileMessage}</p>
                )}

                <button
                  className="primary-button"
                  onClick={() => void handleSaveProfile()}
                  disabled={profileSaving}
                >
                  {profileSaving ? "Saving changes..." : "Save Changes"}
                </button>
              </div>
            </section>
          )}
          =
          <div
            style={{
              marginTop: 25,
              textAlign: "center",
              color: "#a0a5b4",
              fontSize: 10,
            }}
          >
            Fixora · Intelligent assistance, simplified living.
          </div>
        </div>
      </main>
      {user.role === "customer" && (
        <nav className="fixora-app-bottom-nav" aria-label="Main navigation">
          <button
            className={activeMobileTab === "home" ? "active" : ""}
            type="button"
            onClick={() => {
              setActiveMobileTab("home");
              setActiveNav("Overview");
              window.scrollTo({ top: 0, behavior: "smooth" });
            }}
          >
            <LayoutDashboard size={18} />
            <span>Home</span>
          </button>
          <button
            className={activeMobileTab === "book" ? "active" : ""}
            type="button"
            onClick={() => {
              setActiveMobileTab("book");
              setActiveNav("Book");
              setBookingStep(1);
            }}
          >
            <Plus size={19} />
            <span>Book</span>
          </button>
          <button
            className={activeMobileTab === "track" ? "active" : ""}
            type="button"
            onClick={() => {
              setActiveMobileTab("track");
              setActiveNav("My Tasks");
            }}
          >
            <MapPin size={18} />
            <span>Track</span>
          </button>
          <button
            className={activeMobileTab === "receipts" ? "active" : ""}
            type="button"
            onClick={() => {
              setActiveMobileTab("receipts");
              setActiveNav("My Receipts");
              window.scrollTo({ top: 0, behavior: "smooth" });
            }}
          >
            <ReceiptText size={18} />
            <span>Receipts</span>
          </button>
          <button
            className={activeMobileTab === "me" ? "active" : ""}
            type="button"
            onClick={() => {
              setActiveMobileTab("me");
              setActiveNav("Settings");
            }}
          >
            <Users size={18} />
            <span>Me</span>
          </button>
        </nav>
      )}
    </div>
  );
}

export default App;


