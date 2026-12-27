"use client";

import { useParams } from "next/navigation";
import RunTour from "@/components/run-tour";

export default function GuideTourPage() {
  const { id } = useParams();
  return <RunTour id={id} />;
}
