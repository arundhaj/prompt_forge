import { alpha, createTheme } from '@mui/material/styles'
import type { Theme } from '@mui/material/styles'

export type ColorMode = 'light' | 'dark'

/** Material 3 tonal tokens ported from the mockup's --md-* custom properties. */
export interface M3Tokens {
  primaryContainer: string
  onPrimaryContainer: string
  secondaryContainer: string
  onSecondaryContainer: string
  tertiaryContainer: string
  onTertiaryContainer: string
  surfaceLowest: string
  surfaceLow: string
  surfaceContainer: string
  surfaceHigh: string
  surfaceHighest: string
  outline: string
  outlineVariant: string
  onSurfaceVariant: string
  successContainer: string
  onSuccessContainer: string
  warningContainer: string
  onWarningContainer: string
  scrim: string
}

declare module '@mui/material/styles' {
  interface Palette {
    m3: M3Tokens
  }
  interface PaletteOptions {
    m3?: M3Tokens
  }
}

const tokens: Record<ColorMode, M3Tokens & Record<string, string>> = {
  light: {
    primary: '#3F51B5',
    onPrimary: '#FFFFFF',
    secondary: '#585E71',
    surface: '#F8F9FC',
    onSurface: '#1A1C22',
    error: '#BA1A1A',
    onError: '#FFFFFF',
    primaryContainer: '#E0E4FF',
    onPrimaryContainer: '#00105C',
    secondaryContainer: '#DCE2F9',
    onSecondaryContainer: '#151B2C',
    tertiaryContainer: '#FED7F9',
    onTertiaryContainer: '#2B122B',
    surfaceLowest: '#FFFFFF',
    surfaceLow: '#F2F4F8',
    surfaceContainer: '#ECEEF4',
    surfaceHigh: '#E6E8EE',
    surfaceHighest: '#E0E2E9',
    outline: '#747783',
    outlineVariant: '#C4C6D2',
    onSurfaceVariant: '#444752',
    successContainer: '#D4F5DC',
    onSuccessContainer: '#073818',
    warningContainer: '#FEF0C7',
    onWarningContainer: '#5C3D00',
    scrim: 'rgba(15,18,28,.36)',
  },
  dark: {
    primary: '#BAC3FF',
    onPrimary: '#08218A',
    secondary: '#C0C6DD',
    surface: '#111318',
    onSurface: '#E3E4EC',
    error: '#FFB4AB',
    onError: '#690005',
    primaryContainer: '#25389C',
    onPrimaryContainer: '#E0E4FF',
    secondaryContainer: '#404659',
    onSecondaryContainer: '#DCE2F9',
    tertiaryContainer: '#5A3D58',
    onTertiaryContainer: '#FED7F9',
    surfaceLowest: '#0C0E13',
    surfaceLow: '#191B22',
    surfaceContainer: '#1D2027',
    surfaceHigh: '#282B33',
    surfaceHighest: '#33363F',
    outline: '#8E909C',
    outlineVariant: '#444752',
    onSurfaceVariant: '#C4C6D2',
    successContainer: '#143D22',
    onSuccessContainer: '#B7F0C5',
    warningContainer: '#4D3500',
    onWarningContainer: '#FFE08A',
    scrim: 'rgba(0,0,0,.56)',
  },
}

export const monoFontFamily = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

export function buildTheme(mode: ColorMode): Theme {
  const t = tokens[mode]
  return createTheme({
    palette: {
      mode,
      primary: { main: t.primary, contrastText: t.onPrimary },
      secondary: { main: t.secondary },
      error: { main: t.error, contrastText: t.onError },
      background: { default: t.surface, paper: t.surfaceLowest },
      text: { primary: t.onSurface, secondary: t.onSurfaceVariant },
      divider: t.outlineVariant,
      m3: t,
    },
    shape: { borderRadius: 12 },
    typography: {
      fontFamily: "'Roboto', -apple-system, BlinkMacSystemFont, sans-serif",
      fontSize: 14,
      button: { textTransform: 'none', fontWeight: 500 },
    },
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          'html, body, #root': { height: '100%' },
          body: { overflow: 'hidden' },
        },
      },
      MuiButton: {
        defaultProps: { disableElevation: true },
        styleOverrides: { root: { borderRadius: 999, height: 40, padding: '0 20px' } },
      },
      MuiIconButton: {
        styleOverrides: { root: { color: t.onSurfaceVariant } },
      },
      MuiChip: {
        styleOverrides: {
          root: { borderRadius: 8, fontWeight: 500 },
          outlined: { borderColor: t.outlineVariant },
        },
      },
      MuiOutlinedInput: {
        styleOverrides: {
          root: { backgroundColor: t.surfaceLowest },
          notchedOutline: { borderColor: t.outline },
        },
      },
      MuiDialog: {
        styleOverrides: { paper: { borderRadius: 28, backgroundImage: 'none' } },
      },
      MuiBackdrop: {
        styleOverrides: { root: { backgroundColor: t.scrim } },
      },
      MuiTableCell: {
        styleOverrides: {
          head: {
            fontWeight: 700,
            fontSize: 12,
            color: t.onSurfaceVariant,
            backgroundColor: t.surfaceLow,
          },
        },
      },
      MuiTableRow: {
        styleOverrides: {
          root: { '&.MuiTableRow-hover:hover': { backgroundColor: alpha(t.primary, 0.06) } },
        },
      },
    },
  })
}
