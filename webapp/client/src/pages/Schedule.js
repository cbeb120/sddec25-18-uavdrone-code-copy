import React, { useState } from "react";
import { Calendar, momentLocalizer } from "react-big-calendar";
import { format, parseISO } from "date-fns";
import "react-big-calendar/lib/css/react-big-calendar.css";
import { format as dateFnsFormat } from "date-fns";
import { enUS } from "date-fns/locale";

import { DateLocalizer } from "react-big-calendar";
import { dateFnsLocalizer } from "react-big-calendar";

const locales = {
  "en-US": enUS,
};

const localizer = dateFnsLocalizer({
  format: dateFnsFormat,
  parse: parseISO,
  startOfWeek: () => new Date(),
  getDay: (date) => date.getDay(),
  locales,
});

const SchedulePage = ({ routes }) => {
  const [events, setEvents] = useState([]);
  const [selectedDate, setSelectedDate] = useState(null);

  const handleDateSelect = (slotInfo) => {
    setSelectedDate(slotInfo.start);
    const routeName = prompt("Enter route name or ID to schedule:");
    const selectedRoute = routes.find(
      (route) =>
        route.id.toString() === routeName ||
        route.markers.join(" → ") === routeName
    );

    if (selectedRoute) {
      const newEvent = {
        title: `Route ${selectedRoute.id}: ${selectedRoute.markers.join(
          " → "
        )}`,
        start: slotInfo.start,
        end: slotInfo.end,
        allDay: true,
      };
      setEvents([...events, newEvent]);
    } else {
      alert("Route not found.");
    }
  };

  return (
    <div className="container my-4">
      <h2>Schedule Energy Deliveries</h2>
      <Calendar
        localizer={localizer}
        events={events}
        startAccessor="start"
        endAccessor="end"
        selectable
        onSelectSlot={handleDateSelect}
        style={{ height: 600 }}
        views={["month"]}
        popup
      />
    </div>
  );
};

export default SchedulePage;
