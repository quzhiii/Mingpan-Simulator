/**
 * API Client for Xianxia World Engine
 *
 * Handles all communication with the FastAPI backend.
 */

const API_BASE = import.meta.env.VITE_API_BASE || '/api';

export interface GameState {
  world_seed: number;
  turn_count: number;
  clock: {
    year: number;
    month: number;
    day: number;
    hour: number;
  };
  player: {
    entity_id: string;
    name: string;
    hp: number;
    max_hp: number;
    essence: number;
    max_essence: number;
    location: string;
    realm: string;
    innate_stats: Record<string, number>;
    inventory: Record<string, number>;
    karma_vector: Record<string, number>;
    constraints: string[];
  };
}

export interface NewGameResponse {
  state: GameState;
  state_hash: string;
  turn: number;
  available_actions: string[];
}

export interface StepResponse {
  state: GameState;
  state_hash: string;
  turn: number;
  new_events: Record<string, unknown>[];
}

export interface SaveResponse {
  success: boolean;
  slot: string;
  timestamp: string;
}

export interface ReplayResponse {
  success: boolean;
  original_hash: string;
  replay_hash: string;
  match: boolean;
}

export interface ApiError {
  message: string;
  status?: number;
}

export interface ApiResult<T> {
  data?: T;
  error?: ApiError;
}

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResult<T>> {
    const url = `${this.baseUrl}${endpoint}`;
    const response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
      return {
        error: {
          message: error.detail || `HTTP ${response.status}`,
          status: response.status,
        },
      };
    }

    return { data: await response.json() };
  }

  async newGame(
    seed: number = 12345,
    birth_datetime?: string,
    city?: string,
    timezone?: string,
    occupation?: string
  ): Promise<ApiResult<NewGameResponse>> {
    const body: Record<string, unknown> = { seed }
    if (birth_datetime) body.birth_datetime = birth_datetime
    if (city) body.city = city
    if (timezone) body.timezone = timezone
    if (occupation) body.occupation = occupation

    return this.request<NewGameResponse>('/new_game', {
      method: 'POST',
      body: JSON.stringify(body),
    });
  }

  async step(
    eventLog: Record<string, unknown>[],
    action: string,
    params: Record<string, unknown> = {}
  ): Promise<ApiResult<StepResponse>> {
    return this.request<StepResponse>('/step', {
      method: 'POST',
      body: JSON.stringify({
        event_log: eventLog,
        action,
        params,
      }),
    });
  }

  async getState(
    eventLog: Record<string, unknown>[] | null,
    seed: number = 12345
  ): Promise<ApiResult<{ state: GameState; state_hash: string; turn: number; available_actions: string[] }>> {
    const params = new URLSearchParams({
      seed: seed.toString(),
    });
    if (eventLog) {
      params.append('event_log', JSON.stringify(eventLog));
    }
    const response = await fetch(`${this.baseUrl}/state?${params}`);
    if (!response.ok) {
      return {
        error: {
          message: `Failed to get state: HTTP ${response.status}`,
          status: response.status,
        },
      };
    }
    return { data: await response.json() };
  }

  async save(
    eventLog: Record<string, unknown>[],
    slot: string = 'save_1'
  ): Promise<ApiResult<SaveResponse>> {
    return this.request<SaveResponse>('/save', {
      method: 'POST',
      body: JSON.stringify({
        event_log: eventLog,
        slot,
      }),
    });
  }

  async load(slot: string = 'save_1'): Promise<ApiResult<StepResponse>> {
    return this.request<StepResponse>('/load', {
      method: 'POST',
      body: JSON.stringify({ slot }),
    });
  }

  async replay(
    eventLog: Record<string, unknown>[],
    slot: string = 'current'
  ): Promise<ApiResult<ReplayResponse>> {
    return this.request<ReplayResponse>('/replay', {
      method: 'POST',
      body: JSON.stringify({
        event_log: eventLog,
        slot,
      }),
    });
  }

  async getProfile(): Promise<Record<string, unknown>> {
    const response = await fetch(`${this.baseUrl}/profile`);
    if (!response.ok) {
      if (response.status === 404) return {};
      throw new Error('Failed to get profile');
    }
    return response.json();
  }
}

export const api = new ApiClient();
