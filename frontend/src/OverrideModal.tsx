import React, { useState, useEffect } from 'react';

interface Site {
  site_id: number;
  name: string;
  current_count: number;
  capacity: number;
}

interface OverrideModalProps {
  studentId: string;
  currentTermYear: number;
  currentTermTrimester: number;
  onClose: () => void;
}

export const OverrideModal: React.FC<OverrideModalProps> = ({ studentId, currentTermYear, currentTermTrimester, onClose }) => {
  const [sites, setSites] = useState<Site[]>([]);
  const [selectedSite, setSelectedSite] = useState<string>('');
  const [reason, setReason] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Fetch live capacities for currentTerm allocation
    fetch(`http://localhost:8000/api/sites/live-status?term_year=${currentTermYear}&term_trimester=${currentTermTrimester}`)
      .then(res => res.json())
      .then(data => setSites(data))
      .catch(err => console.error("Failed to load live status:", err));
  }, [currentTermYear, currentTermTrimester]);

  const handleSubmit = async () => {
    setLoading(true);
    try {
      const response = await fetch(`http://localhost:8000/api/students/${studentId}/missed`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          reason: reason,
          target_site_id: parseInt(selectedSite, 10)
        })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Error applying override");
      alert(data.message);
      onClose();
    } catch (err: any) {
      alert(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 flex items-center justify-center bg-black bg-opacity-50 z-50">
      <div className="p-6 bg-white rounded-lg shadow-xl w-full max-w-md">
        <h3 className="text-lg font-bold mb-4">Resolve Missed Placement: {studentId}</h3>

        <label className="block text-sm font-medium mb-1">Reason for Missing Rotation</label>
        <select className="w-full border p-2 rounded mb-4" value={reason} onChange={(e) => setReason(e.target.value)}>
          <option value="">-- Select Reason --</option>
          <option value="MEDICAL">Medical Leave / Sick Out</option>
          <option value="DEFERMENT">Academic Term Deferment</option>
          <option value="DISCIPLINARY">Administrative Disciplinary Action</option>
        </select>

        <label className="block text-sm font-medium mb-1">Select New Approved Destination</label>
        <select
          className="w-full border p-2 rounded mb-4"
          value={selectedSite}
          onChange={(e) => setSelectedSite(e.target.value)}
        >
          <option value="">-- Choose Alternative Facility --</option>
          {sites.map(site => {
            const isFull = site.current_count >= site.capacity;
            return (
              <option
                key={site.site_id}
                value={site.site_id}
                disabled={isFull}
                className={isFull ? 'text-gray-400 bg-gray-100' : 'text-black'}
              >
                {site.name} ({site.current_count}/{site.capacity}) {isFull ? '[LOCKED - FULL]' : ''}
              </option>
            );
          })}
        </select>

        <div className="flex justify-end gap-2 mt-4">
          <button onClick={onClose} className="px-4 py-2 bg-gray-200 rounded">Cancel</button>
          <button
            disabled={!selectedSite || !reason || loading}
            onClick={handleSubmit}
            className="px-4 py-2 bg-blue-600 text-white rounded disabled:opacity-50"
          >
            {loading ? "Confirming..." : "Confirm Route"}
          </button>
        </div>
      </div>
    </div>
  );
};
