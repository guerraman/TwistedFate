const HANDS = [
  { name: 'Royal Flush',      pay: 800,  special5: 4000 },
  { name: 'Straight Flush',   pay: 50,   special5: null },
  { name: 'Four of a Kind',   pay: 25,   special5: null },
  { name: 'Full House',       pay: 9,    special5: null },
  { name: 'Flush',            pay: 6,    special5: null },
  { name: 'Straight',         pay: 4,    special5: null },
  { name: 'Three of a Kind',  pay: 3,    special5: null },
  { name: 'Two Pair',         pay: 2,    special5: null },
  { name: 'Jacks or Better',  pay: 1,    special5: null },
];

export function PayTable() {
  return (
    <section className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
      <p className="text-xs text-zinc-500 uppercase tracking-widest mb-3">
        Tabla de pagos · Full Pay 9/6
      </p>
      <table className="w-full text-xs font-mono">
        <thead>
          <tr className="text-zinc-600 border-b border-zinc-800">
            <th className="text-left pb-2 font-normal">Mano</th>
            {[1,2,3,4].map(b => <th key={b} className="text-right pb-2 font-normal">×{b}</th>)}
            <th className="text-right pb-2 font-normal text-yellow-600">×5</th>
          </tr>
        </thead>
        <tbody>
          {HANDS.map(h => (
            <tr key={h.name} className="border-b border-zinc-800/50">
              <td className="py-1.5 text-zinc-300">{h.name}</td>
              {[1,2,3,4].map(b => (
                <td key={b} className="text-right text-zinc-500">{h.pay * b}</td>
              ))}
              <td className="text-right text-yellow-500 font-bold">
                {h.special5 ?? h.pay * 5}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="text-xs text-zinc-600 mt-3">RTP óptimo: 99.54% · Varianza: 19.5</p>
    </section>
  );
}
