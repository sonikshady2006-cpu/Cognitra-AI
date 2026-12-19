import { useState } from 'react'
import { Search, Sparkles, FileText, ArrowRight } from 'lucide-react'
import './SmartSearch.css'

function SmartSearch() {
  const [query, setQuery] = useState('')

  return (
    <div className="smart-search-page">
      <div className="smart-search-heading">
        <span><Sparkles size={15} /> COGNITRA INTELLIGENCE</span>
        <h1>Smart Search</h1>
        <p>Find information across your knowledge collection.</p>
      </div>

      <div className="smart-search-box">
        <Search size={22} />
        <input
          value={query}
          onChange={e => setQuery(e.target.value)}
          placeholder="Search your documents by meaning..."
        />
        <button disabled={!query.trim()}>
          Search <ArrowRight size={17} />
        </button>
      </div>

      <div className="smart-search-empty">
        <div className="smart-search-icon">
          <FileText size={30} />
        </div>
        <h2>Search your knowledge</h2>
        <p>Enter a question or topic to discover relevant information from your documents.</p>
      </div>
    </div>
  )
}

export default SmartSearch