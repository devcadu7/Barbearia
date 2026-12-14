import { classeStatus, rotuloStatus } from '../status'

/** Selo de status de agendamento, sempre com texto. */
export default function Selo({ status }) {
  return <span className={`m1-selo ${classeStatus(status)}`}>{rotuloStatus(status)}</span>
}
