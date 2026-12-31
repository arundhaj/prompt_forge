import Box from '@mui/material/Box'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { monoFontFamily } from '../theme/theme.ts'

const remarkPlugins = [remarkGfm]

// Raw HTML in the source is never rendered (react-markdown escapes it); links open in a new tab.
const components = {
  a: ({ node: _node, ...props }: React.ComponentProps<'a'> & { node?: unknown }) => (
    <a {...props} target="_blank" rel="noopener noreferrer" />
  ),
}

/** Renders model output as markdown. Styled through the theme, so it follows light and dark mode. */
export function MarkdownPreview({ children }: { children: string }) {
  return (
    <Box
      sx={(theme) => ({
        fontSize: 14,
        lineHeight: 1.6,
        wordBreak: 'break-word',
        '& > :first-of-type': { mt: 0 },
        '& > :last-child': { mb: 0 },
        '& h1, & h2, & h3, & h4, & h5, & h6': { mt: 2.5, mb: 1, lineHeight: 1.3, fontWeight: 600 },
        '& h1': { fontSize: '1.6rem' },
        '& h2': { fontSize: '1.3rem' },
        '& h3': { fontSize: '1.15rem' },
        '& h4, & h5, & h6': { fontSize: '1rem' },
        '& p': { my: 1.25 },
        '& ul, & ol': { my: 1.25, pl: 3 },
        '& li': { my: 0.25 },
        '& li > input[type="checkbox"]': { mr: 0.75 },
        '& a': { color: theme.palette.primary.main },
        '& blockquote': {
          m: 0,
          my: 1.5,
          px: 2,
          py: 0.25,
          borderLeft: 4,
          borderColor: theme.palette.m3.outlineVariant,
          color: theme.palette.text.secondary,
        },
        '& hr': { border: 0, borderTop: 1, borderColor: theme.palette.divider, my: 2 },
        '& code': {
          fontFamily: monoFontFamily,
          fontSize: '0.875em',
          px: 0.5,
          borderRadius: 0.5,
          bgcolor: theme.palette.m3.surfaceHigh,
        },
        '& pre': {
          my: 1.5,
          p: 1.5,
          overflow: 'auto',
          borderRadius: 1,
          bgcolor: theme.palette.m3.surfaceHigh,
          border: 1,
          borderColor: theme.palette.divider,
        },
        '& pre code': { p: 0, bgcolor: 'transparent', fontSize: 13, whiteSpace: 'pre' },
        '& table': { display: 'block', maxWidth: '100%', overflow: 'auto', borderCollapse: 'collapse', my: 1.5 },
        '& th, & td': { border: 1, borderColor: theme.palette.divider, px: 1.25, py: 0.75, textAlign: 'left' },
        '& th': { bgcolor: theme.palette.m3.surfaceHigh, fontWeight: 600 },
        '& img': { maxWidth: '100%' },
      })}
    >
      <Markdown remarkPlugins={remarkPlugins} components={components}>
        {children}
      </Markdown>
    </Box>
  )
}
