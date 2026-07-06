import React from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';

const Pagination = ({ nextCursor, onNext, onPrev, hasPrev }) => {
  return (
    <div className="pagination">
      <button 
        className="btn btn-secondary" 
        onClick={onPrev} 
        disabled={!hasPrev}
      >
        <ChevronLeft size={16} />
        Prev
      </button>
      
      <button 
        className="btn btn-secondary" 
        onClick={onNext} 
        disabled={!nextCursor}
      >
        Next
        <ChevronRight size={16} />
      </button>
    </div>
  );
};

export default Pagination;
