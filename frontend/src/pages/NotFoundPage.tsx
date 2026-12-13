import React from "react";
import { Link } from "react-router-dom";
import { MdArrowBack, MdWarning } from "../components/icons/MaterialIcons";
import { M3Banner, M3Header } from "../components/M3Primitives";

export const NotFoundPage: React.FC = () => (
  <div className="space-y-6">
    <M3Header
      title="Không Tìm Thấy Trang (404)"
      subtitle="Đường dẫn bạn truy cập không tồn tại trong hệ thống WebGenBench"
      icon={<MdWarning className="w-8 h-8" />}
    />
    <M3Banner tone="warning">
      Vui lòng kiểm tra lại URL hoặc quay về trang Tổng Quan để tiếp tục thao tác.
    </M3Banner>
    <Link
      to="/"
      className="inline-flex items-center gap-2 rounded-full bg-m3-primary px-5 py-2.5 text-sm font-bold text-m3-onPrimary hover:opacity-90"
    >
      <MdArrowBack className="w-4 h-4" />
      <span>Về Trang Tổng Quan</span>
    </Link>
  </div>
);
