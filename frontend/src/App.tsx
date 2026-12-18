import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Landing } from "./pages/Landing";
import { Workspace } from "./pages/Workspace";
import { Applications } from "./pages/workspace/Applications";
import { Dashboard } from "./pages/workspace/Dashboard";
import { Interviews } from "./pages/workspace/Interviews";
import { Jobs } from "./pages/workspace/Jobs";
import { Resumes } from "./pages/workspace/Resumes";
import { Runs } from "./pages/workspace/Runs";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/app" element={<Workspace />}>
          <Route index element={<Dashboard />} />
          <Route path="resumes" element={<Resumes />} />
          <Route path="jobs" element={<Jobs />} />
          <Route path="applications" element={<Applications />} />
          <Route path="interviews" element={<Interviews />} />
          <Route path="runs" element={<Runs />} />
          <Route path="runs/:runId" element={<Runs />} />
        </Route>
        <Route path="*" element={<Landing />} />
      </Routes>
    </BrowserRouter>
  );
}