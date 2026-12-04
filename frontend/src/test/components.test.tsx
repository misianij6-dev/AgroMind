import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SoilProfile } from "../components/charts/SoilProfile";
import { Caveats, ScoreMeter, SourceTag } from "../components/common/ui";

describe("ScoreMeter", () => {
  it("states the score in words, not only colour", () => {
    render(<ScoreMeter label="Soil" score={82} />);
    expect(screen.getByText("Good")).toBeInTheDocument();
    expect(screen.getByRole("meter", { name: "Soil" })).toHaveAttribute("aria-valuetext", "82 of 100, Good");
  });
  it("shows missing scores as not available", () => {
    render(<ScoreMeter label="Weather" score={null} />);
    expect(screen.getByText("Not available")).toBeInTheDocument();
  });
});

describe("SoilProfile", () => {
  it("labels missing components instead of drawing zero", () => {
    render(
      <SoilProfile components={[
        { key: "S", label: "Soil suitability", weight: 0.25, score: 70 },
        { key: "W", label: "Weather suitability", weight: 0.2, score: null },
      ]} />,
    );
    expect(screen.getByRole("img", { name: "Soil suitability: 70 out of 100" })).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "Weather suitability: missing" })).toBeInTheDocument();
    expect(screen.getByText("Missing: not counted")).toBeInTheDocument();
  });
});

describe("Provenance", () => {
  it("distinguishes lab, estimate and forecast data", () => {
    render(<><SourceTag type="laboratory" /><SourceTag type="external_estimate" /><SourceTag type="forecast" /></>);
    expect(screen.getByText("Lab measured")).toBeInTheDocument();
    expect(screen.getByText("Map estimate")).toBeInTheDocument();
    expect(screen.getByText("Forecast")).toBeInTheDocument();
  });
  it("always shows warnings and missing data", () => {
    render(<Caveats warnings={["Old soil record"]} missing={["Soil texture"]} />);
    expect(screen.getByText("Old soil record")).toBeInTheDocument();
    expect(screen.getByText("Soil texture")).toBeInTheDocument();
  });
});
