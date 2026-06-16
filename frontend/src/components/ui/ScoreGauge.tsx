"use client";

import React, { useEffect, useState } from "react";

interface ScoreGaugeProps {
  score: number;
  size?: "sm" | "md" | "lg";
  label?: string;
  showLabel?: boolean;
}

export default function ScoreGauge({
  score,
  size = "md",
  label = "Score",
  showLabel = true,
}: ScoreGaugeProps) {
  const [animatedScore, setAnimatedScore] = useState(0);

  useEffect(() => {
    const timer = setTimeout(() => {
      setAnimatedScore(score);
    }, 150);
    return () => clearTimeout(timer);
  }, [score]);

  // Size mapping
  const sizeMap = {
    sm: { width: 60, strokeWidth: 5, fontSize: "text-xs" },
    md: { width: 100, strokeWidth: 8, fontSize: "text-lg" },
    lg: { width: 140, strokeWidth: 10, fontSize: "text-2xl" },
  };

  const currentSize = sizeMap[size];
  const radius = (currentSize.width - currentSize.strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (animatedScore / 100) * circumference;

  // Color selection
  const getGaugeColor = (val: number) => {
    if (val >= 90) return "stroke-emerald-500 text-emerald-400";
    if (val >= 75) return "stroke-green-500 text-green-400";
    if (val >= 60) return "stroke-yellow-500 text-yellow-400";
    if (val >= 40) return "stroke-orange-500 text-orange-400";
    return "stroke-red-500 text-red-400";
  };

  const gaugeColors = getGaugeColor(score);

  return (
    <div className="flex flex-col items-center justify-center select-none">
      <div className="relative" style={{ width: currentSize.width, height: currentSize.width }}>
        <svg className="w-full h-full transform -rotate-90">
          {/* Background circle */}
          <circle
            cx={currentSize.width / 2}
            cy={currentSize.width / 2}
            r={radius}
            className="stroke-white/5 fill-none"
            strokeWidth={currentSize.strokeWidth}
          />
          {/* Active indicator circle */}
          <circle
            cx={currentSize.width / 2}
            cy={currentSize.width / 2}
            r={radius}
            className={`fill-none transition-all duration-1000 ease-out ${gaugeColors.split(" ")[0]}`}
            strokeWidth={currentSize.strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
          />
        </svg>
        {/* Score number centered */}
        <div className={`absolute inset-0 flex flex-col items-center justify-center font-extrabold ${currentSize.fontSize} ${gaugeColors.split(" ")[1]}`}>
          {Math.round(animatedScore)}
          {size === "lg" && <span className="text-[10px] text-slate-500 font-semibold mt-0.5">/ 100</span>}
        </div>
      </div>
      {showLabel && label && (
        <span className="mt-2 text-xs font-semibold text-slate-400 tracking-wider uppercase">
          {label}
        </span>
      )}
    </div>
  );
}
