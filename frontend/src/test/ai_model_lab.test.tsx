import { describe, it, expect, vi, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Settings } from '../pages/Settings';
import { api } from '../services/api';

describe('AI Model Lab UI Tests', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('1. Displays all 4 model cards, comparison metrics, and architecture explanation', async () => {
    vi.spyOn(api, 'getCatalogSummary').mockResolvedValue({
      components_count: 1072,
      prices_count: 1131,
      benchmarks_count: 235,
      priced_components_count: 1072,
      cpu_models_available: true,
      gpu_models_available: true,
      categories: {},
    });
    vi.spyOn(api, 'getHealth').mockResolvedValue({ status: 'ok' });
    vi.spyOn(api, 'getMlModels').mockResolvedValue({
      cpu: {
        available: true,
        metadata: {
          selected_algorithm: 'Ridge Regression (alpha=25.0)',
          dataset: { sample_count: 208 },
          metrics: { cv: { r2_mean: 0.921, mae_mean: 2871, rmse_mean: 3997 }, holdout: { r2: 0.971 } },
        },
      },
      gpu: {
        available: true,
        metadata: {
          selected_algorithm: 'Ridge Regression (alpha=0.1)',
          dataset: { sample_count: 96 },
          metrics: { cv: { r2_mean: 0.889, mae_mean: 1858, rmse_mean: 2244 }, holdout: { r2: 0.963 } },
        },
      },
      experimental: {
        cpu: {
          available: true,
          status: 'experimental',
          metadata: {
            selected_algorithm: 'RandomForestRegressor (n_estimators=200, max_depth=12)',
            dataset: { sample_count: 208 },
            metrics: { cv: { r2_mean: 0.883, mae_mean: 3569, rmse_mean: 5163 }, holdout: { r2: 0.969 } },
          },
        },
        gpu: {
          available: true,
          status: 'experimental',
          metadata: {
            selected_algorithm: 'RandomForestRegressor (n_estimators=200, max_depth=12)',
            dataset: { sample_count: 96 },
            metrics: { cv: { r2_mean: 0.781, mae_mean: 2631, rmse_mean: 3455 }, holdout: { r2: 0.785 } },
          },
        },
      },
    });

    render(
      <MemoryRouter>
        <Settings />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('AI Model Lab')).toBeInTheDocument();
      expect(screen.getByText('CPU Ridge Regression')).toBeInTheDocument();
      expect(screen.getByText('GPU Ridge Regression')).toBeInTheDocument();
      expect(screen.getByText('CPU Random Forest Regression')).toBeInTheDocument();
      expect(screen.getByText('GPU Random Forest Regression')).toBeInTheDocument();
    });

    expect(
      screen.getByText(/BuildMate uses Machine Learning models to predict CPU and GPU benchmark performance/i)
    ).toBeInTheDocument();
    expect(screen.getByText('CPU Comparison: Ridge vs Random Forest')).toBeInTheDocument();
    expect(screen.getByText('GPU Comparison: Ridge vs Random Forest')).toBeInTheDocument();
    expect(screen.getAllByText('Production').length).toBe(2);
    expect(screen.getAllByText('Experimental').length).toBe(2);
  });

  it('2. Displays clear Unavailable status without crashing when experimental models are missing', async () => {
    vi.spyOn(api, 'getCatalogSummary').mockResolvedValue({
      components_count: 1072,
      prices_count: 1131,
      benchmarks_count: 235,
      priced_components_count: 1072,
      cpu_models_available: true,
      gpu_models_available: true,
      categories: {},
    });
    vi.spyOn(api, 'getHealth').mockResolvedValue({ status: 'ok' });
    vi.spyOn(api, 'getMlModels').mockResolvedValue({
      cpu: {
        available: true,
        metadata: {
          selected_algorithm: 'Ridge Regression (alpha=25.0)',
          dataset: { sample_count: 208 },
          metrics: { cv: { r2_mean: 0.921, mae_mean: 2871, rmse_mean: 3997 } },
        },
      },
      gpu: {
        available: true,
        metadata: {
          selected_algorithm: 'Ridge Regression (alpha=0.1)',
          dataset: { sample_count: 96 },
          metrics: { cv: { r2_mean: 0.889, mae_mean: 1858, rmse_mean: 2244 } },
        },
      },
      experimental: {
        cpu: { available: false, status: 'unavailable', metadata: {} },
        gpu: { available: false, status: 'unavailable', metadata: {} },
      },
    });

    render(
      <MemoryRouter>
        <Settings />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getAllByText('Unavailable').length).toBe(2);
    });
    expect(screen.getAllByText('Experimental model unavailable').length).toBe(2);
  });
});
