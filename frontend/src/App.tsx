import React, { useState } from 'react';
import { OverrideModal } from './OverrideModal';

function App() {
  const [isModalOpen, setIsModalOpen] = useState(false);

  return (
    <div className="min-h-screen bg-gray-100 p-8">
      <header className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">CATS Dashboard</h1>
        <p className="text-gray-600">Clinical Allocation & Tracking System</p>
      </header>

      <main className="bg-white p-6 rounded-lg shadow">
        <h2 className="text-xl font-semibold mb-4">Actions</h2>

        <div className="flex gap-4">
          <button
            onClick={() => setIsModalOpen(true)}
            className="px-4 py-2 bg-red-600 text-white font-medium rounded hover:bg-red-700 transition"
          >
            Test Override (Missed Site)
          </button>
        </div>
      </main>

      {isModalOpen && (
        <OverrideModal
          studentId="STU-001"
          currentTermYear={2}
          currentTermTrimester={1}
          onClose={() => setIsModalOpen(false)}
        />
      )}
    </div>
  );
}

export default App;
