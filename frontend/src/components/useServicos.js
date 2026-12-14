import { useEffect, useState } from 'react'
import { listarServicos } from '../api'

export default function useServicos() {
  const [servicos, setServicos] = useState([])
  const [estado, setEstado] = useState('carregando') // carregando | ok | erro

  useEffect(() => {
    let vivo = true
    listarServicos()
      .then((d) => vivo && (setServicos(d), setEstado('ok')))
      .catch(() => vivo && setEstado('erro'))
    return () => { vivo = false }
  }, [])

  return { servicos, estado }
}
