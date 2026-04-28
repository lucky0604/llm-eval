import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import AdminPage from './AdminPage'
import { admin, models, judgeModels, tenants, users } from '../api/client'

vi.mock('../api/client', () => ({
  admin: {
    getSettings: vi.fn(),
    updateSettings: vi.fn(),
  },
  models: {
    list: vi.fn(),
  },
  judgeModels: {
    list: vi.fn(),
  },
  tenants: {
    list: vi.fn(),
  },
  users: {
    list: vi.fn(),
  },
}))

describe('AdminPage Langfuse diagnosability', () => {
  beforeEach(() => {
    vi.resetAllMocks()
  })

  it('displays Langfuse diagnostic status after a save', async () => {
    // Mock initial load settings and related lists
    admin.getSettings.mockResolvedValue({
      langfuse_public_key: '',
      langfuse_host: '',
      langfuse_secret_key_configured: false,
      max_concurrent_evaluations: 1,
    })
    models.list.mockResolvedValue([])
    judgeModels.list.mockResolvedValue([])
    tenants.list.mockResolvedValue([])
    users.list.mockResolvedValue([])

    // Simulated backend response after saving settings includes a diagnostic/status message
    admin.updateSettings.mockResolvedValue({ langfuse_validation_status: 'OK: Langfuse diagnosed' })

    render(
      <MemoryRouter>
        <AdminPage user={{ id: 'u1', email: 'admin@example.com', role: 'platform_admin' }} />
      </MemoryRouter>,
    )

    // Switch to the settings tab where the Langfuse section is rendered
    const settingsTab = screen.getByRole('tab', { name: '设置' })
    fireEvent.mouseDown(settingsTab)
    fireEvent.click(settingsTab)

    // Ensure the Langfuse settings section is rendered
    await waitFor(() => expect(screen.getByText('Langfuse 配置')).toBeInTheDocument())

    // Trigger save without altering fields to surface backend diag in a minimal path
    const saveBtn = screen.getByText('保存配置')
    fireEvent.click(saveBtn)

    // Wait for diagnostic message to appear
    await waitFor(() => expect(screen.getByText('OK: Langfuse diagnosed')).toBeInTheDocument())
  })
})
