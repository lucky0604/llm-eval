import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import ResultsPage from './ResultsPage'
import { evaluations } from '../api/client'

vi.mock('../api/client', () => ({
  evaluations: {
    get: vi.fn(),
    metrics: vi.fn(),
    samples: vi.fn(),
  },
}))

describe('ResultsPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('shows the basic-run banner and hides metrics table for basic runs', async () => {
    vi.mocked(evaluations.get).mockResolvedValue({
      id: 'run-1',
      mode: 'basic',
      status: 'succeeded',
      total_samples: 1,
      succeeded_samples: 1,
      failed_samples: 0,
      error_message: null,
    })
    vi.mocked(evaluations.metrics).mockResolvedValue({})
    vi.mocked(evaluations.samples).mockResolvedValue([
      { id: 'sample-1', sample_index: 0, input: 'hello', actual_output: 'world', expected_output: 'world', metric_scores: {}, judge_reasons: null, error: null },
    ])

    render(
      <MemoryRouter initialEntries={['/evaluations/run-1']}>
        <Routes>
          <Route path="/evaluations/:id" element={<ResultsPage />} />
        </Routes>
      </MemoryRouter>,
    )

    await waitFor(() => expect(screen.getByText('Basic Run')).toBeInTheDocument())
    expect(screen.getByText(/No metrics or judge scoring are available/i)).toBeInTheDocument()
    expect(screen.queryByText('Metrics')).not.toBeInTheDocument()
  })
})
