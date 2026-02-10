import React, { useState } from 'react';
import { BookOpen, FileText } from 'lucide-react';

function KnowledgeSourceCard({ sourceDocument, retrievedContext }) {
    const [isExpanded, setIsExpanded] = useState(false);

    if (!sourceDocument || sourceDocument === 'N/A') return null;

    return (
        <div className="knowledge-section">
            <div className="knowledge-header">
                <h4>
                    <BookOpen size={18} className="icon-mr" /> Knowledge Source
                </h4>
                <span className="source-badge">
                    <FileText size={14} style={{ marginRight: '6px', verticalAlign: 'text-bottom' }} />
                    {sourceDocument}
                </span>
            </div>

            <div className="knowledge-body">
                {retrievedContext && (
                    <>
                        <div className="knowledge-label">Retrieved Context Rules</div>
                        <div className="context-preview">
                            {retrievedContext}
                        </div>
                        {/* 
            <button 
              className="expand-btn"
              onClick={() => setIsExpanded(!isExpanded)}
              style={{marginTop: '10px', fontSize: '13px', color: 'var(--primary)', background: 'none', border: 'none', cursor: 'pointer', padding: 0}}
            >
              {isExpanded ? 'Show Less' : 'Show Full Context'}
            </button>
            */}
                    </>
                )}
            </div>
        </div>
    );
}

export default KnowledgeSourceCard;
