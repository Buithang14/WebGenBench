import React, { useState } from "react";
import {
  MdBarChart,
  MdCheckCircle,
  MdGavel,
  MdHistory,
  MdSave,
  MdStar,
  MdTune,
  MdVerifiedUser,
  MdVisibility,
} from "../../../components/icons/MaterialIcons";
import { M3Banner, M3Card, M3Chip, M3Header, M3LoadingState } from "../../../components/M3Primitives";
import { buildApiUrl } from "../../../configs/env";
import { LIKERT_SCORE_LEVELS, VIEWPORT_WIDTHS } from "../../../constants/metrics";
import {
  useBlindSampleDetailQuery,
  useBlindSamplesQuery,
  useRatingAgreementQuery,
  useSubmitBlindRatingMutation,
} from "../api/evaluationApi";

export const BlindRatingPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<"form" | "agreement">("form");
  const [selectedCode, setSelectedCode] = useState<string>("");
  const [vpWidth, setVpWidth] = useState<number>(1440);
  const [showRef, setShowRef] = useState(false);

  const [raterId, setRaterId] = useState("");
  const [layoutScore, setLayoutScore] = useState(4);
  const [aestheticsScore, setAestheticsScore] = useState(4);
  const [readabilityScore, setReadabilityScore] = useState(4);
  const [completenessScore, setCompletenessScore] = useState(5);
  const [comment, setComment] = useState("");
  const [feedback, setFeedback] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  const { data: samples = [], isLoading: samplesLoading } = useBlindSamplesQuery();
  const activeBlindCode =
    selectedCode && samples.some((s) => s.blind_code === selectedCode)
      ? selectedCode
      : samples[0]?.blind_code ?? "";

  const { data: sampleDetail } = useBlindSampleDetailQuery(activeBlindCode, activeTab === "form");
  const { data: agreementRes } = useRatingAgreementQuery(activeTab === "agreement");
  const submitMutation = useSubmitBlindRatingMutation(activeBlindCode);

  const handleSubmit = () => {
    submitMutation.mutate(
      {
        blind_code: activeBlindCode,
        rater_id: raterId,
        layout_score: layoutScore,
        aesthetics_score: aestheticsScore,
        readability_score: readabilityScore,
        completeness_score: completenessScore,
        comment: comment || null,
      },
      {
        onSuccess: () => {
          setComment("");
          setFeedback({
            tone: "success",
            text: `Đã lưu thành công đánh giá của chuyên gia ${raterId} cho mẫu ${activeBlindCode}!`,
          });
        },
        onError: (err: Error) => setFeedback({ tone: "error", text: err.message }),
      }
    );
  };

  const avgRating = ((layoutScore + aestheticsScore + readabilityScore + completenessScore) / 4.0).toFixed(2);
  const currentShot = sampleDetail?.screenshots.find((s) => s.viewport_width === vpWidth);

  return (
    <div className="space-y-6">
      <M3Header
        title="Phòng Chấm Điểm Ẩn Danh (Blind Qualitative Rating)"
        subtitle="Chấm điểm độc lập theo mã ẩn danh Sample #xxx (hoàn toàn ẩn thông tin IDE/Agent ở cả API lẫn UI)"
        icon={<MdGavel className="w-8 h-8" />}
      />

      {feedback && <M3Banner tone={feedback.tone}>{feedback.text}</M3Banner>}

      <div className="flex flex-wrap gap-2 border-b border-m3-outlineVariant pb-2">
        {[
          { id: "form", label: "1. Phiếu Chấm Điểm Ẩn Danh (Rating)" },
          { id: "agreement", label: "2. Độ Đồng Thuận (Inter-Rater)" },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setActiveTab(t.id as "form" | "agreement")}
            className={`rounded-full px-4 py-2 text-sm font-semibold ${
              activeTab === t.id
                ? "bg-m3-primary text-m3-onPrimary"
                : "bg-m3-surfaceContainer text-m3-onSurfaceVariant hover:bg-m3-surfaceContainerHigh"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === "form" ? (
        samplesLoading ? (
          <M3LoadingState message="Đang nạp danh sách mẫu ẩn danh..." />
        ) : samples.length === 0 ? (
          <M3Banner tone="warning">Chưa có mẫu thí nghiệm nào trong hệ thống.</M3Banner>
        ) : (
          <>
            <div className="m3-card">
              <label className="block text-xs font-bold text-m3-onSurfaceVariant mb-1.5">
                Chọn Mẫu Giao Diện Cần Đánh Giá (Mã Ẩn Danh):
              </label>
              <select
                value={activeBlindCode}
                onChange={(e) => setSelectedCode(e.target.value)}
                className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3.5 py-2.5 text-sm font-semibold"
              >
                {samples.map((s) => (
                  <option key={s.blind_code} value={s.blind_code}>
                    Mẫu: {s.blind_code} (Nhiệm vụ: {s.task_id})
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              <div className="lg:col-span-7 m3-card space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 font-bold text-base">
                    <MdVisibility className="w-5 h-5 text-m3-primary" />
                    <span>
                      Mẫu Giao Diện: <code className="font-mono text-m3-primary">{activeBlindCode}</code>
                    </span>
                  </div>

                  <div className="flex gap-1.5">
                    {VIEWPORT_WIDTHS.map((w) => (
                      <button
                        key={w}
                        type="button"
                        onClick={() => setVpWidth(w)}
                        className={`rounded-lg px-3 py-1 text-xs font-bold border ${
                          vpWidth === w
                            ? "bg-m3-primary text-m3-onPrimary border-m3-primary"
                            : "bg-m3-surfaceContainerLowest text-m3-onSurfaceVariant border-m3-outlineVariant"
                        }`}
                      >
                        {w}px ({w === 1440 ? "Desktop" : w === 768 ? "Tablet" : "Mobile"})
                      </button>
                    ))}
                  </div>
                </div>

                {currentShot && currentShot.exists ? (
                  <img
                    src={buildApiUrl(currentShot.image_url)}
                    alt={`${activeBlindCode} ${vpWidth}px`}
                    className="w-full rounded-xl border border-m3-outlineVariant"
                  />
                ) : (
                  <M3Banner tone="info">Chưa có ảnh kết xuất ở kích thước {vpWidth}px.</M3Banner>
                )}

                <div className="pt-2 border-t border-m3-outlineVariant/60">
                  <button
                    type="button"
                    onClick={() => setShowRef((v) => !v)}
                    className="text-xs font-bold text-m3-primary hover:underline"
                  >
                    {showRef ? "Ẩn Ảnh Thiết Kế Gốc" : "Xem Ảnh Thiết Kế Gốc Để Đối Chiếu"}
                  </button>
                  {showRef && sampleDetail?.reference_image_url && (
                    <img
                      src={buildApiUrl(sampleDetail.reference_image_url)}
                      alt="Reference"
                      className="mt-3 w-full rounded-xl border border-m3-outlineVariant"
                    />
                  )}
                </div>
              </div>

              <div className="lg:col-span-5 m3-card space-y-4">
                <div className="m3-card-elevated flex items-center gap-2.5 py-3 px-4">
                  <MdStar className="w-5 h-5 text-m3-primary" />
                  <span className="font-bold text-m3-primary">Phiếu Đánh Giá Chuyên Gia (Thang 1 - 5)</span>
                </div>

                <div>
                  <label className="block text-xs font-bold mb-1">Tên / Mã chuyên gia đánh giá (Rater ID):</label>
                  <input
                    value={raterId}
                    onChange={(e) => setRaterId(e.target.value)}
                    placeholder="Ví dụ: Rater_1, Rater_2, ChuyenGia_A..."
                    className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest px-3 py-2 text-sm"
                  />
                </div>

                {[
                  {
                    title: "1. Bố cục (Layout)",
                    desc: "Khung card căn giữa, khoảng cách padding, cấu trúc tỷ lệ chuẩn.",
                    val: layoutScore,
                    setter: setLayoutScore,
                  },
                  {
                    title: "2. Thẩm mỹ (Aesthetics)",
                    desc: "Độ hài hòa màu sắc, độ tương phản chữ, bóng đổ và hiệu ứng.",
                    val: aestheticsScore,
                    setter: setAestheticsScore,
                  },
                  {
                    title: "3. Dễ đọc (Readability)",
                    desc: "Font chữ dễ đọc, phân cấp thông tin và nhãn label trực quan.",
                    val: readabilityScore,
                    setter: setReadabilityScore,
                  },
                  {
                    title: "4. Đầy đủ (Completeness)",
                    desc: "Đầy đủ trường dữ liệu, icon, tương tác và nút hành động.",
                    val: completenessScore,
                    setter: setCompletenessScore,
                  },
                ].map((c) => (
                  <div key={c.title} className="space-y-1.5">
                    <div className="font-bold text-sm">{c.title}</div>
                    <div className="text-xs text-m3-onSurfaceVariant">{c.desc}</div>
                    <div className="flex gap-2">
                      {LIKERT_SCORE_LEVELS.map((lv) => (
                        <button
                          key={lv}
                          type="button"
                          onClick={() => c.setter(lv)}
                          className={`flex-1 rounded-xl border py-2 text-sm font-bold transition-colors ${
                            c.val === lv
                              ? "bg-m3-primaryContainer border-m3-primary text-m3-onPrimaryContainer"
                              : "bg-m3-surfaceContainerLowest border-m3-outlineVariant text-m3-onSurfaceVariant hover:bg-m3-surfaceContainer"
                          }`}
                        >
                          {lv} ★
                        </button>
                      ))}
                    </div>
                  </div>
                ))}

                <div>
                  <label className="block text-xs font-bold mb-1">Ghi chú / Nhận xét chuyên môn (Tùy chọn):</label>
                  <textarea
                    rows={3}
                    value={comment}
                    onChange={(e) => setComment(e.target.value)}
                    placeholder="Ghi chú về chi tiết giao diện, lỗi hiển thị hoặc điểm sáng..."
                    className="w-full rounded-xl border border-m3-outlineVariant bg-m3-surfaceContainerLowest p-3 text-sm"
                  />
                </div>

                <div className="m3-card-elevated flex items-center justify-between py-3 px-4">
                  <span className="text-sm font-semibold">Điểm Trung Bình Đánh Giá</span>
                  <span className="text-xl font-extrabold text-m3-primary">{avgRating} / 5.0</span>
                </div>

                <button
                  type="button"
                  disabled={submitMutation.isPending}
                  onClick={handleSubmit}
                  className="w-full inline-flex items-center justify-center gap-2 rounded-full bg-m3-primary px-5 py-3 text-sm font-bold text-m3-onPrimary hover:opacity-90"
                >
                  <MdSave className="w-4 h-4" />
                  <span>{submitMutation.isPending ? "Đang lưu..." : "Lưu Điểm Chấm"}</span>
                </button>
              </div>
            </div>

            <div className="m3-card space-y-3">
              <div className="flex items-center gap-2 font-bold text-base">
                <MdHistory className="w-5 h-5 text-m3-primary" />
                <span>Lịch Sử Đánh Giá Của Các Chuyên Gia Cho Mẫu [{activeBlindCode}]</span>
              </div>
              {!sampleDetail || sampleDetail.human_ratings.length === 0 ? (
                <M3Banner tone="info">Mẫu này chưa có đánh giá nào từ chuyên gia.</M3Banner>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {sampleDetail.human_ratings.map((hr, idx) => (
                    <div key={idx} className="m3-card-elevated space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-sm">
                          <b>Chuyên gia:</b> <code className="font-mono">{hr.rater_id}</code>
                        </span>
                        <M3Chip label={`TB: ${hr.average_rating}/5.0`} tone="primary" icon={<MdStar className="w-3 h-3" />} />
                      </div>
                      <div className="text-xs text-m3-onSurfaceVariant">
                        Bố cục: <b>{hr.layout_score}</b> | Thẩm mỹ: <b>{hr.aesthetics_score}</b> | Dễ đọc:{" "}
                        <b>{hr.readability_score}</b> | Hoàn thiện: <b>{hr.completeness_score}</b>
                      </div>
                      <div className="text-sm italic">"{hr.comment || "Không có bình luận"}"</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )
      ) : (
        <div className="space-y-6">
          {!agreementRes ? (
            <M3LoadingState message="Đang tính toán độ đồng thuận..." />
          ) : agreementRes.agreement.status === "NO_DATA" ? (
            <M3Banner tone="info">Chưa có dữ liệu đánh giá nào để tính toán độ đồng thuận.</M3Banner>
          ) : agreementRes.agreement.status === "INSUFFICIENT_RATERS" ? (
            <M3Banner tone="warning">
              {agreementRes.agreement.message} Cần ít nhất 1 mẫu được chấm bởi từ 2 chuyên gia khác nhau.
            </M3Banner>
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <M3Card
                  value={`${agreementRes.agreement.exact_agreement_pct ?? 0}%`}
                  label="Đồng thuận tuyệt đối"
                  secondary="Chấm cùng mức điểm"
                  badge="Exact"
                  icon={<MdCheckCircle className="w-3.5 h-3.5" />}
                />
                <M3Card
                  value={`${agreementRes.agreement.within_one_point_pct ?? 0}%`}
                  label="Đồng thuận (±1 Điểm)"
                  secondary="Chênh lệch tối đa 1 điểm"
                  badge="Within-1"
                  badgeTone="success"
                />
                <M3Card
                  value={`${agreementRes.agreement.mean_score_difference ?? 0}`}
                  label="Độ lệch điểm TB"
                  secondary="Khoảng cách chấm trung bình"
                  badge="Mean Diff"
                  badgeTone="neutral"
                  icon={<MdTune className="w-3.5 h-3.5" />}
                />
                <M3Card
                  value={
                    agreementRes.agreement.overall_weighted_kappa !== null &&
                    agreementRes.agreement.overall_weighted_kappa !== undefined
                      ? agreementRes.agreement.overall_weighted_kappa.toFixed(3)
                      : (agreementRes.agreement.kappa_reliability_estimate ?? 0).toFixed(2)
                  }
                  label="Weighted Cohen's Kappa"
                  secondary={`ICC: ${agreementRes.agreement.overall_icc ?? "N/A"} | Alpha: ${
                    agreementRes.agreement.overall_krippendorff_alpha ?? "N/A"
                  }`}
                  badge={agreementRes.agreement.agreement_level ?? "Kappa"}
                  icon={<MdVerifiedUser className="w-3.5 h-3.5" />}
                />
              </div>

              <div className="m3-card space-y-3">
                <div className="flex items-center gap-2 font-bold text-base">
                  <MdBarChart className="w-5 h-5 text-m3-primary" />
                  <span>Tổng Hợp Điểm Đồng Thuận Theo Từng Mẫu (Consensus Summary)</span>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm text-left border-collapse">
                    <thead>
                      <tr className="bg-m3-surfaceContainer border-b border-m3-outlineVariant text-m3-onSurfaceVariant">
                        <th className="py-2 px-3 font-bold">Mã Mẫu</th>
                        <th className="py-2 px-3 font-bold">Số Người Chấm</th>
                        <th className="py-2 px-3 font-bold">Điểm TB</th>
                        <th className="py-2 px-3 font-bold">SD</th>
                        <th className="py-2 px-3 font-bold">Bố Cục</th>
                        <th className="py-2 px-3 font-bold">Thẩm Mỹ</th>
                        <th className="py-2 px-3 font-bold">Dễ Đọc</th>
                        <th className="py-2 px-3 font-bold">Hoàn Thiện</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-m3-outlineVariant/60">
                      {agreementRes.consensus.map((row) => (
                        <tr key={row.blind_code}>
                          <td className="py-2 px-3 font-mono font-bold text-m3-primary">{row.blind_code}</td>
                          <td className="py-2 px-3">{row.rater_count}</td>
                          <td className="py-2 px-3 font-bold">{row.overall_avg.toFixed(2)}</td>
                          <td className="py-2 px-3">±{row.overall_std.toFixed(2)}</td>
                          <td className="py-2 px-3">
                            {row.layout_stats.mean.toFixed(1)} ± {row.layout_stats.std.toFixed(1)}
                          </td>
                          <td className="py-2 px-3">
                            {row.aesthetics_stats.mean.toFixed(1)} ± {row.aesthetics_stats.std.toFixed(1)}
                          </td>
                          <td className="py-2 px-3">
                            {row.readability_stats.mean.toFixed(1)} ± {row.readability_stats.std.toFixed(1)}
                          </td>
                          <td className="py-2 px-3">
                            {row.completeness_stats.mean.toFixed(1)} ± {row.completeness_stats.std.toFixed(1)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
};
