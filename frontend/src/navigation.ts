export const pages=['Fleet Overview','Engine Explorer','Engine Digital Twin','Sensor Analytics','RUL Predictions','Maintenance Center','Model Performance','Data Pipeline Monitoring'];
export function pageFromHash(hash:string){try{const value=decodeURIComponent(hash.replace(/^#/,''));return pages.includes(value)?value:pages[0]}catch{return pages[0]}}
