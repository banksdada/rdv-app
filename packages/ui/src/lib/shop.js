import { BookOpen, PenLine, ClipboardList, FileText, GraduationCap } from "lucide-react";

export const CATEGORIES = ["Revision guide", "Workbook", "Mock exam", "Past paper pack", "Lesson bundle"];

export const CATEGORY_META = {
  "Revision guide": { icon: BookOpen, tile: "bg-primary text-primary-foreground" },
  Workbook: { icon: PenLine, tile: "bg-accent text-accent-foreground" },
  "Mock exam": { icon: ClipboardList, tile: "bg-secondary text-primary" },
  "Past paper pack": { icon: FileText, tile: "bg-sidebar text-sidebar-primary" },
  "Lesson bundle": { icon: GraduationCap, tile: "bg-chart-4 text-primary-foreground" },
};