import {
  Bot,
  FlaskConical,
  Home,
  Mail,
  Newspaper,
  Rss,
  Settings2,
  UserRound,
  Users,
  Workflow,
  type LucideIcon,
} from "lucide-react";

export type NavItem = {
  href: string;
  label: string;
  icon: LucideIcon;
};

/** Pantallas de configuración (estilo panel). */
export const panelNav: NavItem[] = [
  { href: "/", label: "Inicio", icon: Home },
  { href: "/usuarios", label: "Usuarios", icon: Users },
  { href: "/fuentes", label: "Fuentes", icon: Rss },
  { href: "/procesamiento", label: "Procesamiento", icon: Workflow },
  { href: "/correo", label: "Correo", icon: Mail },
  { href: "/ia", label: "IA", icon: Bot },
  { href: "/cuenta", label: "Mi cuenta", icon: UserRound },
];

/** Pantallas que muestran noticias (estilo editorial). */
export const edicionNav: NavItem[] = [
  { href: "/edicion", label: "Edición del día", icon: Newspaper },
  { href: "/laboratorio", label: "Laboratorio", icon: FlaskConical },
  { href: "/vista-previa", label: "Vista previa del correo", icon: Mail },
];

export const panelHome: NavItem = { href: "/", label: "Volver al panel", icon: Settings2 };

/** true si la ruta actual pertenece a la sección del enlace. */
export function isActive(pathname: string, href: string): boolean {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(`${href}/`);
}
