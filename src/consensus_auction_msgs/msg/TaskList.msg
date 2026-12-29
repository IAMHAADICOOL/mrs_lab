# Auctioneer -> bidders: "these tasks are for sale".
# Without tasks it means: this layer is sold, lock your schedule and send it.
int32 auction_round         # goes up by 1 with every offer that has tasks
int32 layer                 # 1 = first set of free tasks (TF), 2 = the next one, ...
int32 awards_before         # how many awards were sent before this offer. An offer and an award are on
                            # different topics, so the offer can arrive first. The bidder then waits.
string[] bidders            # the robots that may bid in this round
Task[] tasks
