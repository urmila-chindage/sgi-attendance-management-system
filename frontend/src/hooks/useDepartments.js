import { useState, useEffect } from 'react';
import { instituteAdminAPI } from '../lib/api';

const FALLBACK_BRANCHES = [
  { value: 'Computer', label: 'Computer' },
  { value: 'Mechanical', label: 'Mechanical' },
  { value: 'Civil', label: 'Civil' },
  { value: 'Electrical', label: 'Electrical' },
  { value: 'Electronics', label: 'Electronics' },
  { value: 'Basic Sci. & Humanities', label: 'Basic Sci. & Humanities' },
];

export function useDepartments() {
  const [departments, setDepartments] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetch = async () => {
      try {
        const res = await instituteAdminAPI.getMyDepartments();
        const depts = res.data;
        if (depts && depts.length > 0) {
          setDepartments(depts.map(d => ({ value: d.name, label: d.name })));
        } else {
          setDepartments(FALLBACK_BRANCHES);
        }
      } catch {
        setDepartments(FALLBACK_BRANCHES);
      }
      finally { setLoading(false); }
    };
    fetch();
  }, []);

  return { departments, loading };
}
