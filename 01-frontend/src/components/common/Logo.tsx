import React from "react";
import { BRAND } from "@/constants/brand";
import { cn } from "@/utils/cn";

interface LogoProps {
  variant?: "dark" | "light" | "neon";
  className?: string;
  height?: number;
}

export const Logo: React.FC<LogoProps> = ({ variant = "dark", className, height = 38 }) => {
  const src =
    variant === "neon"
      ? BRAND.assets.logoNeon
      : variant === "light"
        ? BRAND.assets.logoLight
        : BRAND.assets.logo;

  return (
    <img
      src={src}
      alt={BRAND.name}
      style={{ height }}
      className={cn("w-auto select-none object-contain", className)}
    />
  );
};

export const LogoSymbol: React.FC<LogoProps> = ({ variant = "dark", className, height = 34 }) => (
  <img
    src={variant === "light" ? BRAND.assets.symbolLight : BRAND.assets.symbol}
    alt={BRAND.shortName}
    style={{ height, width: height }}
    className={cn("select-none object-contain", className)}
  />
);
