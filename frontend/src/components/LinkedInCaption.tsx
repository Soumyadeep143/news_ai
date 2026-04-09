// LinkedIn caption preview component

import React from 'react';

interface LinkedInCaptionProps {
  caption: string;
  onCaptionChange?: (caption: string) => void;
}

export default function LinkedInCaption({ caption, onCaptionChange }: LinkedInCaptionProps) {
  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h3 className="text-lg font-semibold mb-4">LinkedIn Caption Preview</h3>
      <textarea
        value={caption}
        onChange={(e) => onCaptionChange?.(e.target.value)}
        className="w-full border rounded p-3 mb-4 h-32 resize-none"
        placeholder="Edit or generate a caption..."
      />
      <div className="text-sm text-gray-600">
        Character count: {caption.length} / 3000
      </div>
    </div>
  );
}
