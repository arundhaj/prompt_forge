import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Container from '@mui/material/Container'
import Typography from '@mui/material/Typography'

export default function HelloWorld() {
  return (
    <Container component="main" maxWidth="sm" sx={{ py: 4 }}>
      <Card>
        <CardContent>
          <Typography variant="h4" component="h1" gutterBottom>
            Hello, World!
          </Typography>
          <Typography sx={{ color: 'text.secondary' }}>
            Welcome to Prompt Forge.
          </Typography>
        </CardContent>
      </Card>
    </Container>
  )
}
