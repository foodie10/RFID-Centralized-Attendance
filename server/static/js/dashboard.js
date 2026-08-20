async function loadAttendance()
{
    try
    {
        const response =
            await fetch("/api/attendance");

        const data =
            await response.json();

        const table =
            document.getElementById("attendance");

        table.innerHTML = "";

        data.forEach(row =>
        {
            const tr =
                document.createElement("tr");

            tr.innerHTML = `

                <td>${row.timestamp}</td>

                <td>${row.room_id}</td>

                <td>${row.roll_no}</td>

                <td>${row.name}</td>

                <td>${row.status}</td>

            `;

            table.appendChild(tr);
        });

    }
    catch(error)
    {
        console.log(error);
    }
}

loadAttendance();

setInterval(
    loadAttendance,
    3000
);