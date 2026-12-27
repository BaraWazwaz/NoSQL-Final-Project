"use client";

import { useParams } from "next/navigation";
import BookingDetails from "@/components/booking-details";
import LoadPage from "@/components/load-page";
import { useApi } from "@/util/hooks";

export default function DeskBookingPage() {
  const { id } = useParams();
  const booking = useApi(`/bookings/${id}`);
  return <LoadPage from={booking}>{(data) => <BookingDetails staff booking={data} onChange={booking.reload} />}</LoadPage>;
}
