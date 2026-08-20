async function loadStaff()
{

    try
    {

        const response =
            await fetch(
                "/api/staff/location"
            );


        if(!response.ok)
        {
            return;
        }


        const staff =
            await response.json();


        const grid =
            document.getElementById(
                "staffGrid"
            );


        grid.innerHTML = "";


        staff.forEach(person =>
        {

            const card =
                document.createElement(
                    "div"
                );


            const available =
                person.available;


            card.className =
                "staff-card " +
                (available
                    ? "available"
                    : "unavailable");


            card.innerHTML = `

                <div class="staff-top">

                    <div class="staff-avatar">
                        ${person.name
                            .charAt(0)}
                    </div>

                    <div>

                        <h2>
                            ${person.name}
                        </h2>

                        <p>
                            ${person.designation}
                        </p>

                    </div>

                </div>


                <div class="status">

                    <span class="status-dot
                        ${available
                            ? "green"
                            : "gray"}">
                    </span>

                    ${person.status}

                </div>


                <div class="info-row">

                    <span>
                        Department
                    </span>

                    <strong>
                        ${person.department}
                    </strong>

                </div>


                <div class="info-row">

                    <span>
                        Current / Last Room
                    </span>

                    <strong>
                        ${person.room}
                    </strong>

                </div>


                <div class="info-row">

                    <span>
                        Last Scan
                    </span>

                    <strong>
                        ${person.last_scan}
                    </strong>

                </div>

            `;


            grid.appendChild(card);

        });

    }

    catch(error)
    {

        console.error(
            "Staff location error:",
            error
        );

    }

}


loadStaff();


setInterval(
    loadStaff,
    5000
);