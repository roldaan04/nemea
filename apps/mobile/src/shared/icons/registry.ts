/**
 * Registro de iconos de la app (ADR 0010): nombre SEMÁNTICO → icono de Phosphor.
 *
 * - Las pantallas piden iconos por su significado (`'coins'`, `'back'`), nunca por el nombre de la
 *   librería: cambiar un dibujo o la librería entera cuesta un cambio aquí.
 * - Cada icono se importa por su ruta (`phosphor-react-native/src/icons/X`): Metro no descarta lo
 *   que no se usa, y la raíz del paquete metería en el bundle los 1.512 iconos con sus 6 pesos.
 */
import type { Icon } from 'phosphor-react-native';

import { ArrowLeftIcon } from 'phosphor-react-native/src/icons/ArrowLeft';
import { ArrowRightIcon } from 'phosphor-react-native/src/icons/ArrowRight';
import { ArrowsClockwiseIcon } from 'phosphor-react-native/src/icons/ArrowsClockwise';
import { BellIcon } from 'phosphor-react-native/src/icons/Bell';
import { BellRingingIcon } from 'phosphor-react-native/src/icons/BellRinging';
import { BellSlashIcon } from 'phosphor-react-native/src/icons/BellSlash';
import { BookOpenIcon } from 'phosphor-react-native/src/icons/BookOpen';
import { CalendarDotsIcon } from 'phosphor-react-native/src/icons/CalendarDots';
import { CameraIcon } from 'phosphor-react-native/src/icons/Camera';
import { CameraRotateIcon } from 'phosphor-react-native/src/icons/CameraRotate';
import { CaretRightIcon } from 'phosphor-react-native/src/icons/CaretRight';
import { ChartBarIcon } from 'phosphor-react-native/src/icons/ChartBar';
import { CheckIcon } from 'phosphor-react-native/src/icons/Check';
import { CheckCircleIcon } from 'phosphor-react-native/src/icons/CheckCircle';
import { CloudSlashIcon } from 'phosphor-react-native/src/icons/CloudSlash';
import { CoinsIcon } from 'phosphor-react-native/src/icons/Coins';
import { CopyIcon } from 'phosphor-react-native/src/icons/Copy';
import { CrownIcon } from 'phosphor-react-native/src/icons/Crown';
import { DiamondIcon } from 'phosphor-react-native/src/icons/Diamond';
import { EnvelopeIcon } from 'phosphor-react-native/src/icons/Envelope';
import { EyeIcon } from 'phosphor-react-native/src/icons/Eye';
import { EyeSlashIcon } from 'phosphor-react-native/src/icons/EyeSlash';
import { FileTextIcon } from 'phosphor-react-native/src/icons/FileText';
import { FireIcon } from 'phosphor-react-native/src/icons/Fire';
import { FlameIcon } from 'phosphor-react-native/src/icons/Flame';
import { FlagIcon } from 'phosphor-react-native/src/icons/Flag';
import { FunnelIcon } from 'phosphor-react-native/src/icons/Funnel';
import { HourglassIcon } from 'phosphor-react-native/src/icons/Hourglass';
import { HouseIcon } from 'phosphor-react-native/src/icons/House';
import { ImageSquareIcon } from 'phosphor-react-native/src/icons/ImageSquare';
import { InfoIcon } from 'phosphor-react-native/src/icons/Info';
import { LightbulbIcon } from 'phosphor-react-native/src/icons/Lightbulb';
import { ListChecksIcon } from 'phosphor-react-native/src/icons/ListChecks';
import { LockIcon } from 'phosphor-react-native/src/icons/Lock';
import { MagnifyingGlassMinusIcon } from 'phosphor-react-native/src/icons/MagnifyingGlassMinus';
import { MedalIcon } from 'phosphor-react-native/src/icons/Medal';
import { MedalMilitaryIcon } from 'phosphor-react-native/src/icons/MedalMilitary';
import { MoonIcon } from 'phosphor-react-native/src/icons/Moon';
import { PaperPlaneTiltIcon } from 'phosphor-react-native/src/icons/PaperPlaneTilt';
import { PencilSimpleIcon } from 'phosphor-react-native/src/icons/PencilSimple';
import { RankingIcon } from 'phosphor-react-native/src/icons/Ranking';
import { RepeatIcon } from 'phosphor-react-native/src/icons/Repeat';
import { PlusIcon } from 'phosphor-react-native/src/icons/Plus';
import { ProhibitIcon } from 'phosphor-react-native/src/icons/Prohibit';
import { QuestionIcon } from 'phosphor-react-native/src/icons/Question';
import { ShareNetworkIcon } from 'phosphor-react-native/src/icons/ShareNetwork';
import { ShieldCheckIcon } from 'phosphor-react-native/src/icons/ShieldCheck';
import { SignInIcon } from 'phosphor-react-native/src/icons/SignIn';
import { SignOutIcon } from 'phosphor-react-native/src/icons/SignOut';
import { SparkleIcon } from 'phosphor-react-native/src/icons/Sparkle';
import { StarIcon } from 'phosphor-react-native/src/icons/Star';
import { TargetIcon } from 'phosphor-react-native/src/icons/Target';
import { TimerIcon } from 'phosphor-react-native/src/icons/Timer';
import { TrashIcon } from 'phosphor-react-native/src/icons/Trash';
import { TrendUpIcon } from 'phosphor-react-native/src/icons/TrendUp';
import { TrophyIcon } from 'phosphor-react-native/src/icons/Trophy';
import { UserIcon } from 'phosphor-react-native/src/icons/User';
import { UserCircleMinusIcon } from 'phosphor-react-native/src/icons/UserCircleMinus';
import { UserMinusIcon } from 'phosphor-react-native/src/icons/UserMinus';
import { UserPlusIcon } from 'phosphor-react-native/src/icons/UserPlus';
import { UsersIcon } from 'phosphor-react-native/src/icons/Users';
import { UsersThreeIcon } from 'phosphor-react-native/src/icons/UsersThree';
import { VideoCameraIcon } from 'phosphor-react-native/src/icons/VideoCamera';
import { WalletIcon } from 'phosphor-react-native/src/icons/Wallet';
import { WarningCircleIcon } from 'phosphor-react-native/src/icons/WarningCircle';
import { WifiSlashIcon } from 'phosphor-react-native/src/icons/WifiSlash';
import { XIcon } from 'phosphor-react-native/src/icons/X';

export const ICONS = {
  // Navegación y acciones (funcionales)
  home: HouseIcon,
  challenges: TargetIcon,
  ranking: RankingIcon,
  friends: UsersIcon,
  profile: UserIcon,
  back: ArrowLeftIcon,
  forward: ArrowRightIcon,
  chevronRight: CaretRightIcon,
  close: XIcon,
  add: PlusIcon,
  check: CheckIcon,
  share: ShareNetworkIcon,
  copy: CopyIcon,
  refresh: ArrowsClockwiseIcon,
  attempts: RepeatIcon,
  send: PaperPlaneTiltIcon,
  edit: PencilSimpleIcon,
  delete: TrashIcon,
  filter: FunnelIcon,
  email: EnvelopeIcon,
  logIn: SignInIcon,
  logOut: SignOutIcon,
  camera: CameraIcon,
  switchCamera: CameraRotateIcon,
  video: VideoCameraIcon,
  image: ImageSquareIcon,
  document: FileTextIcon,
  show: EyeIcon,
  hide: EyeSlashIcon,
  notifications: BellIcon,
  notificationsActive: BellRingingIcon,
  notificationsOff: BellSlashIcon,
  quietHours: MoonIcon,
  guide: BookOpenIcon,
  help: QuestionIcon,
  addFriend: UserPlusIcon,
  removeFriend: UserMinusIcon,
  group: UsersThreeIcon,
  block: ProhibitIcon,
  wallet: WalletIcon,
  stats: ChartBarIcon,
  calendar: CalendarDotsIcon,
  timer: TimerIcon,
  rules: ListChecksIcon,
  technique: LightbulbIcon,
  warmUp: FireIcon,
  safety: ShieldCheckIcon,
  flag: FlagIcon,
  info: InfoIcon,
  // Estados
  success: CheckCircleIcon,
  error: WarningCircleIcon,
  offline: CloudSlashIcon,
  noConnection: WifiSlashIcon,
  notFound: MagnifyingGlassMinusIcon,
  notFriends: UserCircleMinusIcon,
  locked: LockIcon,
  pending: HourglassIcon,
  // Recompensas y gamificación
  coins: CoinsIcon,
  diamond: DiamondIcon,
  xp: StarIcon,
  trophy: TrophyIcon,
  medal: MedalIcon,
  crown: CrownIcon,
  achievement: MedalMilitaryIcon,
  record: TrendUpIcon,
  sparkle: SparkleIcon,
  streak: FlameIcon,
} as const satisfies Record<string, Icon>;

export type IconName = keyof typeof ICONS;
