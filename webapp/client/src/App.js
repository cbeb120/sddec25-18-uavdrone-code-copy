import React from "react";
import { BrowserRouter as Router, Route, Routes } from "react-router-dom";
import Home from "./pages/Home";
import Schedule from "./pages/Schedule";
import Admin from "./pages/Admin";
import LoginSignup from "./pages/LoginSignup";

function App() {
  return (
    <Router>
      <div>
        {/* App Header - Optional */}
        <header>
          <h1>SDDEC25-18 UAV Assisted Energy Delivery</h1>
        </header>

        {/* Define Routes */}
        <Routes>
          <Route path="/home" element={<Home />} /> {/* Home Page */}
          <Route path="/admin" element={<Admin />} /> {/* Admin Page */}
          <Route path="/" element={<LoginSignup />} /> {/* Login Page */}
          <Route path="/schedule" element={<Schedule />} />
          {/* Scheduling Page */}
        </Routes>
      </div>
    </Router>
  );
}

export default App;
