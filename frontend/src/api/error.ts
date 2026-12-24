export interface ApiErrorBody {
  error: {
    code: string
    message: string
    details: { field: string; reason: string }[]
    request_id: string
  }
}

export class ApiError extends Error {
  constructor(readonly status: number, readonly code: string, message: string, readonly requestId?: string) {
    super([status || '', code, message, requestId].filter(Boolean).join(' · '))
    this.name = 'ApiError'
  }
}
