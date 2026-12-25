const STYLES = {
  green: "bg-green-100 text-green-800",
  red: "bg-red-100 text-red-800",
  gray: "bg-gray-100 text-gray-700",
  blue: "bg-indigo-100 text-indigo-800",
};

export default function SkillChips({ skills, color = "gray", emptyText = "None" }) {
  if (!skills || skills.length === 0) {
    return <p className="text-sm text-gray-500">{emptyText}</p>;
  }
  return (
    <ul className="flex flex-wrap gap-2">
      {skills.map((skill) => (
        <li key={skill} className={`rounded-full px-3 py-1 text-sm ${STYLES[color]}`}>
          {skill}
        </li>
      ))}
    </ul>
  );
}