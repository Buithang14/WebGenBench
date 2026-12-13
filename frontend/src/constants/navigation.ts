export interface NavRouteItem {
  to: string;
  label: string;
  iconName:
    | "dashboard"
    | "tasks"
    | "experiments"
    | "inspect"
    | "rating"
    | "analytics"
    | "weights"
    | "export";
  end?: boolean;
}

export const NAV_ITEMS: readonly NavRouteItem[] = [
  { to: "/", label: "Tổng Quan", iconName: "dashboard", end: true },
  { to: "/tasks", label: "Quản Lý Bài Tập", iconName: "tasks" },
  { to: "/experiments", label: "Điều Khiển Thí Nghiệm", iconName: "experiments" },
  { to: "/inspect", label: "Chi Tiết Lần Chạy", iconName: "inspect" },
  { to: "/rating", label: "Chấm Điểm Ẩn Danh", iconName: "rating" },
  { to: "/analytics", label: "Phân Tích & Biểu Đồ", iconName: "analytics" },
  { to: "/weights", label: "Cấu Hình & Trọng Số", iconName: "weights" },
  { to: "/export", label: "Xuất Báo Cáo", iconName: "export" },
];
