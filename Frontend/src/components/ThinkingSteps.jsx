function ThinkingSteps({ steps }) {
  if (!steps || steps.length === 0) return null

  return (
    <div className="thinking-section">
      <div className="thinking-header">
        <h4>AI Thinking Process</h4>
        <span>{steps.length} steps</span>
      </div>
      <div className="thinking-body">
        {steps.map((step, idx) => (
          <div key={idx} className="thinking-step">
            <div className="step-number">{step.step_number}</div>
            <div className="step-content">
              <div className="step-name">{step.step_name}</div>
              <span className="step-tool">{step.tool_used}</span>
              <div className="step-output">{step.output_data}</div>
              <div className="step-duration">{step.duration_ms}ms</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default ThinkingSteps
