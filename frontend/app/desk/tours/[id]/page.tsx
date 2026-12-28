"use client";

import { useParams } from "next/navigation";
import RunTour from "@/components/run-tour";

export default function DeskTourPage() {
  const { id } = useParams();
  return <RunTour id={id} desk />;
}
